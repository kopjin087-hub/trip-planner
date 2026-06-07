"""LangChain 工具定义 — HTTP直连优先，MCP降级备用（含重试）

策略: HTTP直连高德API (~200ms) → 失败时降级到MCP (~3-4s)
所有工具调用和HTTP请求均应用3次重试机制。
"""

import httpx
from langchain_core.tools import tool
from loguru import logger
from ..config import get_settings
from ..core.cache import amap_cache, get_amap_cache_key
from ..core.retry import with_mcp_retry
from ..core.exceptions import ServiceUnavailableError

AMAP_BASE = "https://restapi.amap.com/v3"


def _get_key() -> str:
    return get_settings().amap_api_key


@with_mcp_retry
def _http_get(path: str, params: dict) -> dict:
    """同步HTTP GET请求（3次重试）"""
    params["key"] = _get_key()
    with httpx.Client(timeout=10) as client:
        resp = client.get(f"{AMAP_BASE}/{path}", params=params)
        data = resp.json()
        if data.get("status") != "1" and data.get("infocode") != "10000":
            raise ServiceUnavailableError(
                message=f"高德API返回异常: {data.get('info', '未知错误')}",
                service="amap"
            )
        return data


@with_mcp_retry
def _mcp_fallback(tool_name: str, arguments: dict) -> str:
    """MCP降级方案（较慢但兼容性好，3次重试）"""
    try:
        from ..services.amap_service import get_amap_mcp_tool
        mcp = get_amap_mcp_tool()
        logger.info(f"降级到MCP: {tool_name}")
        return str(mcp.run({
            "action": "call_tool",
            "tool_name": tool_name,
            "arguments": arguments,
        }))
    except Exception as e:
        logger.error(f"MCP降级也失败: {e}")
        raise ServiceUnavailableError(
            message=f"工具 {tool_name} 调用失败（HTTP和MCP均失败）",
            service=tool_name
        )


@tool
def search_attractions(keywords: str, city: str) -> str:
    """搜索指定城市的景点信息（HTTP直连，MCP降级备用）

    Args:
        keywords: 搜索关键词
        city: 城市名称
    """
    cache_key = get_amap_cache_key("poi", keywords, city)
    if cache_key in amap_cache:
        logger.debug(f"缓存命中: POI {keywords}@{city}")
        return amap_cache[cache_key]

    try:
        data = _http_get("place/text", {
            "keywords": keywords, "city": city,
            "citylimit": "true", "extensions": "all", "offset": 20,
        })
        result = str({"status": data.get("status"), "pois": data.get("pois", [])})
        amap_cache[cache_key] = result
        return result
    except Exception as e:
        logger.warning(f"HTTP POI搜索失败 ({e})，降级MCP")
        try:
            return _mcp_fallback("maps_text_search", {
                "keywords": keywords, "city": city, "citylimit": "true"
            })
        except ServiceUnavailableError:
            return str({"error": f"景点搜索失败: {e}"})


@tool
def search_hotels(keywords: str, city: str) -> str:
    """搜索指定城市的酒店信息（HTTP直连，MCP降级备用）"""
    cache_key = get_amap_cache_key("hotel", keywords, city)
    if cache_key in amap_cache:
        logger.debug(f"缓存命中: Hotel {keywords}@{city}")
        return amap_cache[cache_key]

    try:
        data = _http_get("place/text", {
            "keywords": keywords, "city": city,
            "citylimit": "true", "types": "酒店", "offset": 10,
        })
        result = str({"status": data.get("status"), "pois": data.get("pois", [])})
        amap_cache[cache_key] = result
        return result
    except Exception as e:
        logger.warning(f"HTTP酒店搜索失败 ({e})，降级MCP")
        try:
            return _mcp_fallback("maps_text_search", {
                "keywords": keywords, "city": city, "citylimit": "true"
            })
        except ServiceUnavailableError:
            return str({"error": f"酒店搜索失败: {e}"})


@tool
def query_weather(city: str) -> str:
    """查询指定城市的天气信息（HTTP直连，MCP降级备用）"""
    cache_key = get_amap_cache_key("weather", city)
    if cache_key in amap_cache:
        logger.debug(f"缓存命中: Weather {city}")
        return amap_cache[cache_key]

    try:
        data = _http_get("weather/weatherInfo", {
            "city": city, "extensions": "all",
        })
        result = str({"forecasts": data.get("forecasts", [])})
        amap_cache[cache_key] = result
        return result
    except Exception as e:
        logger.warning(f"HTTP天气查询失败 ({e})，降级MCP")
        try:
            return _mcp_fallback("maps_weather", {"city": city})
        except ServiceUnavailableError:
            return str({"error": f"天气查询失败: {e}"})


# ============ 增强工具：Tavily 实时搜索 & Web 抓取 ============


@tool
def search_attraction_info(attraction_name: str, city: str = "") -> str:
    """搜索景点的最新实时信息（Tavily AI 搜索引擎）

    获取: 开放时间、门票价格、游玩攻略、最新公告、游客评价。
    专为 AI Agent 设计，返回结构化结果。

    Args:
        attraction_name: 景点名称，如\"故宫博物院\"
        city: 所在城市（可选），如\"北京\"
    """
    try:
        from ..services.tavily_search_service import search_attraction_info as _search
        result = _search(attraction_name, city)
        # 格式化为 LLM 易读的文本
        lines = []
        if result.get("answer"):
            lines.append(f"📝 AI 摘要: {result['answer']}")
        lines.append(f"\n📎 搜索结果 ({len(result.get('results', []))} 条):")
        for i, r in enumerate(result.get("results", []), 1):
            date_str = f" ({r.get('published_date', '')})" if r.get("published_date") else ""
            lines.append(
                f"{i}. {r['title']}{date_str}\n"
                f"   {r['content'][:200]}...\n"
                f"   🔗 {r['url']}"
            )
        return "\n".join(lines) if lines else "未找到相关信息"
    except ValueError as e:
        # API Key 未配置，降级到免费方案
        logger.info(f"Tavily 未配置 ({e})，降级到免费搜索")
        from ..services.search_service import web_search
        return web_search(f"{city} {attraction_name} 开放时间 门票 攻略".strip(), max_results=5)
    except Exception as e:
        logger.warning(f"Tavily 搜索失败: {e}")
        return str({"error": f"搜索失败: {e}"})


@tool
def search_city_news(city: str) -> str:
    """搜索城市最新旅游资讯（活动、天气预警、交通管制等）

    Args:
        city: 城市名称，如\"北京\"
    """
    try:
        from ..services.tavily_search_service import search_travel_news
        result = search_travel_news(city, days=7)
        lines = [f"📰 {city} 最新旅游资讯:"]
        for i, r in enumerate(result.get("results", []), 1):
            lines.append(f"{i}. {r['title']} — {r['content'][:150]}...")
        return "\n".join(lines) if len(lines) > 1 else "未找到相关资讯"
    except ValueError:
        from ..services.search_service import web_search
        return web_search(f"{city} 最新活动 天气预警 交通", max_results=5)
    except Exception as e:
        logger.warning(f"Tavily 新闻搜索失败: {e}")
        return ""


@tool
def fetch_attraction_detail(url: str) -> str:
    """抓取网页获取景点的详细信息

    Args:
        url: 网页URL
    """
    from ..services.fetch_service import fetch_url

    return fetch_url(url, max_length=5000)
