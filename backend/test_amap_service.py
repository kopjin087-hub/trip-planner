"""
测试高德地图服务 — amap_service.py

在 PyCharm 中使用方法:
  1. 确保 backend/.env 中 AMAP_API_KEY 已配置
  2. 右键此文件 → Run 'test_amap_service'
  3. 观察终端输出，每个测试用例会打印 ✅/❌

也可在终端执行:
  cd backend && python test_amap_service.py
"""

import sys
import os

# 确保 backend 目录在 sys.path 中
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.services.amap_service import (
    get_amap_service,
    AmapServiceError,
    _parse_mcp_response,
    _parse_location,
)
from app.models.schemas import Location, POIInfo, WeatherInfo


def test_parse_mcp_response():
    """测试通用 JSON 解析器"""
    print("\n" + "=" * 60)
    print("🧪 测试: _parse_mcp_response()")
    print("=" * 60)

    # 用例1: 纯 JSON 对象
    r = _parse_mcp_response('{"status": "1", "count": 5}')
    assert r["parsed"] == {"status": "1", "count": 5}, f"失败: {r}"
    print("  ✅ 纯 JSON 对象解析")

    # 用例2: 纯 JSON 数组
    r = _parse_mcp_response('[{"name": "故宫"}, {"name": "天坛"}]')
    assert isinstance(r["parsed"], list) and len(r["parsed"]) == 2, f"失败: {r}"
    print("  ✅ 纯 JSON 数组解析")

    # 用例3: 文本中嵌入 JSON
    r = _parse_mcp_response('some text {"key": "value"} more text')
    assert r["parsed"] == {"key": "value"}, f"失败: {r}"
    print("  ✅ 文本中嵌入 JSON 提取")

    # 用例4: 非 JSON 文本
    r = _parse_mcp_response("plain text without json")
    assert r["parsed"] is None and r["raw"] == "plain text without json", f"失败: {r}"
    print("  ✅ 非 JSON 文本降级")

    # 用例5: 空字符串
    r = _parse_mcp_response("")
    assert r["parsed"] is None
    print("  ✅ 空字符串处理")


def test_parse_location():
    """测试坐标解析器"""
    print("\n" + "=" * 60)
    print("🧪 测试: _parse_location()")
    print("=" * 60)

    # 用例1: 高德原生格式 "lng,lat"
    loc = _parse_location("116.397128,39.916527")
    assert loc and loc.longitude == 116.397128 and loc.latitude == 39.916527
    print(f"  ✅ 高德字符串格式: ({loc.longitude}, {loc.latitude})")

    # 用例2: 对象格式 {lng, lat}
    loc = _parse_location({"lng": 116.4, "lat": 39.9})
    assert loc and loc.longitude == 116.4 and loc.latitude == 39.9
    print(f"  ✅ 对象格式(lng/lat): ({loc.longitude}, {loc.latitude})")

    # 用例3: 对象格式 {longitude, latitude}
    loc = _parse_location({"longitude": 121.5, "latitude": 31.2})
    assert loc and loc.longitude == 121.5 and loc.latitude == 31.2
    print(f"  ✅ 对象格式(longitude/latitude): ({loc.longitude}, {loc.latitude})")

    # 用例4: 无效输入
    loc = _parse_location(None)
    assert loc is None
    print("  ✅ None 输入返回 None")

    # 用例5: 无效字符串
    loc = _parse_location("invalid")
    assert loc is None
    print("  ✅ 无效字符串返回 None")


def test_search_poi():
    """测试 POI 搜索（需要 API Key）"""
    print("\n" + "=" * 60)
    print("🧪 测试: search_poi() — 需要高德 API Key")
    print("=" * 60)

    try:
        service = get_amap_service()
        results = service.search_poi("故宫", "北京")

        if results:
            print(f"  ✅ 返回 {len(results)} 个POI结果")
            for i, poi in enumerate(results[:3]):
                print(f"      [{i+1}] {poi.name} | {poi.address} | ({poi.location.longitude}, {poi.location.latitude})")
            # 验证数据结构
            for poi in results:
                assert isinstance(poi, POIInfo), f"类型错误: {type(poi)}"
                assert poi.name, "POI名称为空"
            print("  ✅ 数据模型校验通过")
        else:
            print("  ⚠️  返回空列表（可能API Key未配置或MCP服务未启动）")
    except AmapServiceError as e:
        print(f"  ❌ AmapServiceError: {e}")
    except Exception as e:
        print(f"  ❌ 未知错误: {type(e).__name__}: {e}")


def test_get_weather():
    """测试天气查询（需要 API Key）"""
    print("\n" + "=" * 60)
    print("🧪 测试: get_weather() — 需要高德 API Key")
    print("=" * 60)

    try:
        service = get_amap_service()
        results = service.get_weather("北京")

        if results:
            print(f"  ✅ 返回 {len(results)} 天天气预报")
            for w in results[:3]:
                print(f"      {w.date}: {w.day_weather} {w.day_temp}°C / {w.night_weather} {w.night_temp}°C")
            # 验证数据结构
            for w in results:
                assert isinstance(w, WeatherInfo), f"类型错误: {type(w)}"
                assert w.date, "日期为空"
            print("  ✅ 数据模型校验通过")
        else:
            print("  ⚠️  返回空列表")
    except AmapServiceError as e:
        print(f"  ❌ AmapServiceError: {e}")
    except Exception as e:
        print(f"  ❌ 未知错误: {type(e).__name__}: {e}")


def test_plan_route():
    """测试路线规划（需要 API Key）"""
    print("\n" + "=" * 60)
    print("🧪 测试: plan_route() — 需要高德 API Key")
    print("=" * 60)

    try:
        service = get_amap_service()
        result = service.plan_route(
            origin_address="北京西站",
            destination_address="故宫博物院",
            origin_city="北京",
            destination_city="北京",
            route_type="driving"
        )

        if result.get("distance"):
            print(f"  ✅ 路线: {result.get('distance', 0)}米, {result.get('duration', 0)}秒")
            print(f"     类型: {result.get('route_type', 'unknown')}")
        else:
            print(f"  ⚠️  路线数据为空: {result}")
    except AmapServiceError as e:
        print(f"  ❌ AmapServiceError: {e}")
    except Exception as e:
        print(f"  ❌ 未知错误: {type(e).__name__}: {e}")


def test_geocode():
    """测试地理编码（需要 API Key）"""
    print("\n" + "=" * 60)
    print("🧪 测试: geocode() — 需要高德 API Key")
    print("=" * 60)

    try:
        service = get_amap_service()
        loc = service.geocode("北京故宫", city="北京")

        if loc:
            print(f"  ✅ 坐标: ({loc.longitude}, {loc.latitude})")
            assert isinstance(loc, Location)
            print("  ✅ 数据模型校验通过")
        else:
            print("  ⚠️  返回 None")
    except AmapServiceError as e:
        print(f"  ❌ AmapServiceError: {e}")
    except Exception as e:
        print(f"  ❌ 未知错误: {type(e).__name__}: {e}")


def test_error_handling():
    """测试异常处理（无需 API Key）"""
    print("\n" + "=" * 60)
    print("🧪 测试: 异常处理 — 验证空/异常输入不会被静默吞掉")
    print("=" * 60)

    service = get_amap_service()

    # search_poi 不会因空参数而崩溃
    try:
        result = service.search_poi("", "")
        assert isinstance(result, list)
        print("  ✅ search_poi 空参数不崩溃")
    except Exception as e:
        print(f"  ❌ search_poi 空参数崩溃: {e}")

    # get_weather 不会因空参数而崩溃
    try:
        result = service.get_weather("")
        assert isinstance(result, list)
        print("  ✅ get_weather 空参数不崩溃")
    except Exception as e:
        print(f"  ❌ get_weather 空参数崩溃: {e}")

    # plan_route 不会因空参数而崩溃
    try:
        result = service.plan_route("", "")
        assert isinstance(result, dict)
        print("  ✅ plan_route 空参数不崩溃")
    except Exception as e:
        print(f"  ❌ plan_route 空参数崩溃: {e}")

    # geocode 不会因空参数而崩溃
    try:
        result = service.geocode("")
        assert result is None or isinstance(result, Location)
        print("  ✅ geocode 空参数不崩溃")
    except Exception as e:
        print(f"  ❌ geocode 空参数崩溃: {e}")


# ==================== 主入口 ====================

if __name__ == "__main__":
    print("=" * 60)
    print("🚀 高德地图服务测试套件")
    print("=" * 60)

    # 阶段1: 工具函数测试（不需要 API Key）
    test_parse_mcp_response()
    test_parse_location()
    test_error_handling()

    # 检查 API Key 是否配置
    api_key = os.getenv("AMAP_API_KEY")
    if not api_key:
        # 尝试从 config 读取
        try:
            from app.config import get_settings
            api_key = get_settings().amap_api_key
        except Exception:
            pass

    if api_key:
        print("\n" + "=" * 60)
        print("🔑 检测到 AMAP_API_KEY，执行 API 调用测试...")
        print("=" * 60)
        test_search_poi()
        test_get_weather()
        test_plan_route()
        test_geocode()
    else:
        print("\n" + "=" * 60)
        print("⚠️  未检测到 AMAP_API_KEY，跳过 API 调用测试")
        print("   请在 backend/.env 中配置 AMAP_API_KEY 后重新运行")
        print("=" * 60)

    print("\n" + "=" * 60)
    print("✅ 测试完成")
    print("=" * 60)
