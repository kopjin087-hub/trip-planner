"""高德地图MCP服务封装"""

from typing import List, Dict, Any, Optional
import json
import re
from loguru import logger
from hello_agents.tools import MCPTool
from ..config import get_settings
from ..models.schemas import Location, POIInfo, WeatherInfo
from ..core.cache import amap_cache
from ..core.retry import with_mcp_retry

# 全局MCP工具实例
_amap_mcp_tool = None


# ==================== 自定义异常 ====================

class AmapServiceError(Exception):
    """高德地图服务异常，用于区分MCP调用层错误"""
    pass


# ==================== 通用工具函数 ====================

def _parse_mcp_response(result: str) -> dict:
    """
    解析 MCP 工具返回的原始字符串，提取 JSON 数据。

    采用三级降级策略:
      1) 直接 json.loads 解析
      2) 正则提取 {...} 后解析
      3) 正则提取 [...] 后解析
      4) 返回原始文本（parsed=None，调用方自行降级）

    Returns:
        {"raw": str, "parsed": dict|list|None}
    """
    if not result or not isinstance(result, str):
        return {"raw": str(result), "parsed": None}

    # 策略1: 直接解析
    try:
        data = json.loads(result)
        return {"raw": result, "parsed": data}
    except json.JSONDecodeError:
        pass

    # 策略2: 正则提取 JSON 对象
    json_match = re.search(r'\{.*\}', result, re.DOTALL)
    if json_match:
        try:
            data = json.loads(json_match.group())
            return {"raw": result, "parsed": data}
        except json.JSONDecodeError:
            pass

    # 策略3: 正则提取 JSON 数组
    json_match = re.search(r'\[.*\]', result, re.DOTALL)
    if json_match:
        try:
            data = json.loads(json_match.group())
            return {"raw": result, "parsed": data}
        except json.JSONDecodeError:
            pass

    # 无法解析，返回原始文本
    return {"raw": result, "parsed": None}


def _parse_location(loc: Any) -> Optional[Location]:
    """解析坐标，兼容两种格式:
       - 字符串 "lng,lat" (高德原生格式)
       - 对象 {"lng": ..., "lat": ...} / {"longitude": ..., "latitude": ...}
    """
    if loc is None:
        return None
    if isinstance(loc, str):
        parts = loc.split(",")
        if len(parts) == 2:
            try:
                return Location(longitude=float(parts[0]), latitude=float(parts[1]))
            except ValueError:
                return None
    if isinstance(loc, dict):
        lng = loc.get("lng") or loc.get("longitude")
        lat = loc.get("lat") or loc.get("latitude")
        if lng is not None and lat is not None:
            return Location(longitude=float(lng), latitude=float(lat))
    return None


def get_amap_mcp_tool() -> MCPTool:
    """
    获取高德地图MCP工具实例(单例模式)

    Returns:
        MCPTool实例
    """
    global _amap_mcp_tool

    if _amap_mcp_tool is None:
        settings = get_settings()

        if not settings.amap_api_key:
            raise ValueError("高德地图API Key未配置,请在.env文件中设置AMAP_API_KEY")

        # 创建MCP工具
        _amap_mcp_tool = MCPTool(
            name="amap",
            description="高德地图服务,支持POI搜索、路线规划、天气查询等功能",
            server_command=["uvx", "amap-mcp-server"],
            env={"AMAP_MAPS_API_KEY": settings.amap_api_key},
            auto_expand=True  # 自动展开为独立工具
        )

        logger.info("高德地图MCP工具初始化成功")
        logger.info(f"   MCP工具数量: {len(_amap_mcp_tool._available_tools)}")

        # 打印可用工具列表
        if _amap_mcp_tool._available_tools:
            logger.debug("   可用工具:")
            for tool in _amap_mcp_tool._available_tools[:5]:  # 只打印前5个
                logger.debug(f"     - {tool.get('name', 'unknown')}")
            if len(_amap_mcp_tool._available_tools) > 5:
                logger.debug(f"     ... 还有 {len(_amap_mcp_tool._available_tools) - 5} 个工具")

    return _amap_mcp_tool


class AmapService:
    """高德地图服务封装类"""

    def __init__(self):
        """初始化服务"""
        self.mcp_tool = get_amap_mcp_tool()

    def search_poi(self, keywords: str, city: str, citylimit: bool = True) -> List[POIInfo]:
        """
        搜索POI

        Args:
            keywords: 搜索关键词
            city: 城市
            citylimit: 是否限制在城市范围内

        Returns:
            POI信息列表（解析失败时返回空列表并打印警告）
        """
        # [BACKUP] 原实现（保留以备回滚）
        # def search_poi(self, keywords: str, city: str, citylimit: bool = True) -> List[POIInfo]:
        #     try:
        #         result = self.mcp_tool.run({
        #             "action": "call_tool",
        #             "tool_name": "maps_text_search",
        #             "arguments": {
        #                 "keywords": keywords,
        #                 "city": city,
        #                 "citylimit": str(citylimit).lower()
        #             }
        #         })
        #         print(f"POI搜索结果: {result[:200]}...")
        #         # TODO: 解析实际的POI数据
        #         return []
        #     except Exception as e:
        #         print(f"❌ POI搜索失败: {str(e)}")
        #         return []

        try:
            raw = self.mcp_tool.run({
                "action": "call_tool",
                "tool_name": "maps_text_search",
                "arguments": {
                    "keywords": keywords,
                    "city": city,
                    "citylimit": str(citylimit).lower()
                }
            })

            if not raw:
                logger.warning(f"POI搜索返回空结果: keywords={keywords}, city={city}")
                return []

            parsed = _parse_mcp_response(raw)
            logger.debug(f"POI搜索结果(raw): {raw[:200]}...")

            if parsed["parsed"] is None:
                logger.warning(f"POI搜索结果无法解析为JSON，返回空列表")
                return []

            data = parsed["parsed"]

            # 兼容两种返回格式：高德原生 "pois" / 通用 "results"
            poi_list = data.get("pois") or data.get("results") or []
            if isinstance(data, list):
                poi_list = data

            # 检查首个POI是否缺失坐标（amap-mcp-server 的 maps_text_search
            # 可能不返回 location 字段，需通过 maps_geo 单独获取）
            _first = poi_list[0] if poi_list else {}
            _has_location = bool(
                _first.get("location") or _first.get("lng")
                or _first.get("longitude")
            )
            if not _has_location:
                logger.info("MCP Server 返回的POI不含坐标，可通过 geocode() 按地址获取精确坐标")

            results = []
            for item in poi_list:
                try:
                    # 探测所有可能的坐标字段
                    loc = (_parse_location(item.get("location"))
                           or _parse_location(item.get("lng"))
                           or _parse_location(item.get("longitude"))
                           or _parse_location(item.get("coordinates")))
                    if loc is None:
                        # MCP Server 未返回坐标时使用默认值，避免下游LLM报错
                        loc = Location(longitude=0.0, latitude=0.0)

                    results.append(POIInfo(
                        id=str(item.get("id", item.get("uid", ""))),
                        name=str(item.get("name", "未知景点")),
                        type=str(item.get("type", item.get("category", "景点"))),
                        address=str(item.get("address", "")),
                        location=loc,
                        tel=item.get("tel"),
                    ))
                except Exception as e:
                    logger.warning(f"跳过无法解析的POI条目: {e}")
                    continue

            logger.info(f"POI搜索成功: 找到{len(results)}个结果")
            return results

        except AmapServiceError:
            raise
        except Exception as e:
            raise AmapServiceError(f"POI搜索失败 [keywords={keywords}, city={city}]: {str(e)}")

    def get_weather(self, city: str) -> List[WeatherInfo]:
        """
        查询天气

        Args:
            city: 城市名称

        Returns:
            天气信息列表（解析失败时返回空列表并打印警告）
        """
        # [BACKUP] 原实现（保留以备回滚）
        # def get_weather(self, city: str) -> List[WeatherInfo]:
        #     try:
        #         result = self.mcp_tool.run({
        #             "action": "call_tool",
        #             "tool_name": "maps_weather",
        #             "arguments": {
        #                 "city": city
        #             }
        #         })
        #         print(f"天气查询结果: {result[:200]}...")
        #         # TODO: 解析实际的天气数据
        #         return []
        #     except Exception as e:
        #         print(f"❌ 天气查询失败: {str(e)}")
        #         return []

        try:
            raw = self.mcp_tool.run({
                "action": "call_tool",
                "tool_name": "maps_weather",
                "arguments": {"city": city}
            })

            if not raw:
                logger.warning(f"天气查询返回空结果: city={city}")
                return []

            parsed = _parse_mcp_response(raw)
            logger.debug(f"天气查询结果(raw): {raw[:200]}...")

            if parsed["parsed"] is None:
                logger.warning(f"天气查询结果无法解析为JSON，返回空列表")
                return []

            data = parsed["parsed"]

            # 兼容两种返回格式: "forecasts" (高德原生) / "results"
            forecast_list = data.get("forecasts") or data.get("results") or []
            if isinstance(data, list):
                forecast_list = data

            results = []
            for item in forecast_list:
                try:
                    # 高德天气字段映射:
                    #   dayweather → day_weather, daytemp → day_temp
                    #   nightweather → night_weather, nighttemp → night_temp
                    #   daywind → wind_direction, daypower → wind_power
                    results.append(WeatherInfo(
                        date=str(item.get("date", "")),
                        day_weather=str(item.get("dayweather", "")),
                        night_weather=str(item.get("nightweather", "")),
                        day_temp=item.get("daytemp", 0),
                        night_temp=item.get("nighttemp", 0),
                        wind_direction=str(item.get("daywind", "")),
                        wind_power=str(item.get("daypower", "")),
                    ))
                except Exception as e:
                    logger.warning(f"跳过无法解析的天气条目: {e}")
                    continue

            logger.info(f"天气查询成功: 获取{len(results)}天预报")
            return results

        except AmapServiceError:
            raise
        except Exception as e:
            raise AmapServiceError(f"天气查询失败 [city={city}]: {str(e)}")

    def plan_route(
        self,
        origin_address: str,
        destination_address: str,
        origin_city: Optional[str] = None,
        destination_city: Optional[str] = None,
        route_type: str = "walking"
    ) -> Dict[str, Any]:
        """
        规划路线

        Args:
            origin_address: 起点地址
            destination_address: 终点地址
            origin_city: 起点城市
            destination_city: 终点城市
            route_type: 路线类型 (walking/driving/transit)

        Returns:
            路线信息字典，包含:
              - distance: 距离(米)
              - duration: 预估耗时(秒)
              - route_type: 路线类型
              - raw: 原始返回(供前端使用)
        """
        # [BACKUP] 原实现（保留以备回滚）
        # def plan_route(self, origin_address, destination_address,
        #                origin_city=None, destination_city=None, route_type="walking"):
        #     try:
        #         tool_map = {
        #             "walking": "maps_direction_walking_by_address",
        #             "driving": "maps_direction_driving_by_address",
        #             "transit": "maps_direction_transit_integrated_by_address"
        #         }
        #         tool_name = tool_map.get(route_type, "maps_direction_walking_by_address")
        #         arguments = {"origin_address": origin_address, "destination_address": destination_address}
        #         if route_type == "transit":
        #             if origin_city: arguments["origin_city"] = origin_city
        #             if destination_city: arguments["destination_city"] = destination_city
        #         else:
        #             if origin_city: arguments["origin_city"] = origin_city
        #             if destination_city: arguments["destination_city"] = destination_city
        #         result = self.mcp_tool.run({
        #             "action": "call_tool", "tool_name": tool_name, "arguments": arguments
        #         })
        #         print(f"路线规划结果: {result[:200]}...")
        #         # TODO: 解析实际的路线数据
        #         return {}
        #     except Exception as e:
        #         print(f"❌ 路线规划失败: {str(e)}")
        #         return {}

        try:
            tool_map = {
                "walking": "maps_direction_walking_by_address",
                "driving": "maps_direction_driving_by_address",
                "transit": "maps_direction_transit_integrated_by_address"
            }
            tool_name = tool_map.get(route_type, "maps_direction_walking_by_address")

            arguments = {
                "origin_address": origin_address,
                "destination_address": destination_address
            }
            if route_type == "transit":
                if origin_city:
                    arguments["origin_city"] = origin_city
                if destination_city:
                    arguments["destination_city"] = destination_city
            else:
                if origin_city:
                    arguments["origin_city"] = origin_city
                if destination_city:
                    arguments["destination_city"] = destination_city

            raw = self.mcp_tool.run({
                "action": "call_tool",
                "tool_name": tool_name,
                "arguments": arguments
            })

            if not raw:
                logger.warning(f"路线规划返回空结果: {origin_address} → {destination_address}")
                return {}

            parsed = _parse_mcp_response(raw)
            logger.debug(f"路线规划结果(raw): {raw[:200]}...")

            result = {
                "distance": 0,
                "duration": 0,
                "route_type": route_type,
                "raw": raw,
            }

            if parsed["parsed"] and isinstance(parsed["parsed"], dict):
                data = parsed["parsed"]
                route = data.get("route") or data

                # distance/duration 优先从 paths[0] 取（高德MCP实际返回格式），
                # 其次从 route 顶层取
                paths = route.get("paths", [])
                if paths and isinstance(paths, list) and isinstance(paths[0], dict):
                    result["distance"] = int(float(paths[0].get("distance", 0)))
                    result["duration"] = int(float(paths[0].get("duration", 0)))
                    steps = paths[0].get("steps", [])
                else:
                    result["distance"] = int(float(route.get("distance", 0)))
                    result["duration"] = int(float(route.get("duration", 0)))
                    steps = route.get("steps", [])

                if steps:
                    result["description"] = " → ".join(
                        step.get("instruction", "") for step in steps[:5]
                    )

            logger.info(f"路线规划成功: {result.get('distance', 0)}米, {result.get('duration', 0)}秒")
            return result

        except AmapServiceError:
            raise
        except Exception as e:
            raise AmapServiceError(
                f"路线规划失败 [{origin_address} → {destination_address}, "
                f"type={route_type}]: {str(e)}"
            )

    def geocode(self, address: str, city: Optional[str] = None) -> Optional[Location]:
        """
        地理编码(地址转坐标)

        Args:
            address: 地址
            city: 城市

        Returns:
            经纬度坐标，解析失败时返回 None
        """
        # [BACKUP] 原实现（保留以备回滚）
        # def geocode(self, address: str, city: Optional[str] = None) -> Optional[Location]:
        #     try:
        #         arguments = {"address": address}
        #         if city: arguments["city"] = city
        #         result = self.mcp_tool.run({
        #             "action": "call_tool", "tool_name": "maps_geo", "arguments": arguments
        #         })
        #         print(f"地理编码结果: {result[:200]}...")
        #         # TODO: 解析实际的坐标数据
        #         return None
        #     except Exception as e:
        #         print(f"❌ 地理编码失败: {str(e)}")
        #         return None

        try:
            arguments = {"address": address}
            if city:
                arguments["city"] = city

            raw = self.mcp_tool.run({
                "action": "call_tool",
                "tool_name": "maps_geo",
                "arguments": arguments
            })

            if not raw:
                logger.warning(f"地理编码返回空结果: address={address}")
                return None

            parsed = _parse_mcp_response(raw)
            logger.debug(f"地理编码结果(raw): {raw[:200]}...")

            if parsed["parsed"] is None:
                logger.warning(f"地理编码结果无法解析为JSON")
                return None

            data = parsed["parsed"]

            # 兼容格式:
            #   MCP实际: {"return": [{"location": "lng,lat", ...}]}
            #   高德原生: {"geocodes": [{"location": "lng,lat", ...}]}
            #   简化格式: {"location": "lng,lat"}
            geocodes = (data.get("return") or data.get("geocodes") or [])
            if geocodes and isinstance(geocodes, list):
                loc_str = geocodes[0].get("location", "")
            else:
                loc_str = data.get("location", "")

            location = _parse_location(loc_str)
            if location:
                logger.info(f"地理编码成功: ({location.longitude}, {location.latitude})")
            else:
                logger.warning(f"无法从地理编码结果中提取坐标: {loc_str}")
            return location

        except AmapServiceError:
            raise
        except Exception as e:
            raise AmapServiceError(f"地理编码失败 [address={address}, city={city}]: {str(e)}")

    def get_poi_detail(self, poi_id: str) -> Dict[str, Any]:
        """
        获取POI详情

        Args:
            poi_id: POI ID

        Returns:
            POI详情信息
        """
        # [BACKUP] 原实现（保留以备回滚）
        # def get_poi_detail(self, poi_id: str) -> Dict[str, Any]:
        #     try:
        #         result = self.mcp_tool.run({
        #             "action": "call_tool", "tool_name": "maps_search_detail",
        #             "arguments": {"id": poi_id}
        #         })
        #         print(f"POI详情结果: {result[:200]}...")
        #         import json, re
        #         json_match = re.search(r'\{.*\}', result, re.DOTALL)
        #         if json_match:
        #             data = json.loads(json_match.group())
        #             return data
        #         return {"raw": result}
        #     except Exception as e:
        #         print(f"❌ 获取POI详情失败: {str(e)}")
        #         return {}

        try:
            raw = self.mcp_tool.run({
                "action": "call_tool",
                "tool_name": "maps_search_detail",
                "arguments": {"id": poi_id}
            })

            if not raw:
                logger.warning(f"POI详情返回空结果: id={poi_id}")
                return {}

            parsed = _parse_mcp_response(raw)
            logger.debug(f"POI详情结果(raw): {raw[:200]}...")

            if parsed["parsed"] is not None:
                return parsed["parsed"]

            # 无法解析为JSON，返回原始文本
            return {"raw": raw}

        except AmapServiceError:
            raise
        except Exception as e:
            raise AmapServiceError(f"获取POI详情失败 [id={poi_id}]: {str(e)}")


# 创建全局服务实例
_amap_service = None


def get_amap_service() -> AmapService:
    """获取高德地图服务实例(单例模式)"""
    global _amap_service

    if _amap_service is None:
        _amap_service = AmapService()

    return _amap_service
