"""高德地图 HTTP API 直连 — 绕过 MCP 子进程，大幅提速

替代 amap_service.py 中的 mcp_tool.run() 调用，
从 ~3-4s/次 降到 ~200ms/次。
"""

import httpx
from typing import List, Optional
from ..config import get_settings
from ..models.schemas import Location, WeatherInfo
from ..core.cache import amap_cache, get_amap_cache_key


AMAP_BASE = "https://restapi.amap.com/v3"


def _get_key() -> str:
    return get_settings().amap_api_key


# ==================== POI 搜索 ====================

async def search_poi_http(keywords: str, city: str, citylimit: bool = True) -> str:
    """HTTP直连高德POI搜索 → 返回与MCP工具相同格式的JSON字符串"""
    cache_key = get_amap_cache_key("poi", keywords, city, citylimit)
    if cache_key in amap_cache:
        return amap_cache[cache_key]

    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(f"{AMAP_BASE}/place/text", params={
            "key": _get_key(),
            "keywords": keywords,
            "city": city,
            "citylimit": "true" if citylimit else "false",
            "extensions": "all",
            "offset": 20,
        })
        data = resp.json()

    result = _format_poi_result(data)
    amap_cache[cache_key] = result
    return result


def _format_poi_result(data: dict) -> str:
    """格式化POI结果为MCP兼容格式"""
    pois = data.get("pois", [])
    return str({"status": data.get("status"), "pois": pois})


# ==================== 天气查询 ====================

async def get_weather_http(city: str) -> str:
    """HTTP直连高德天气查询"""
    cache_key = get_amap_cache_key("weather", city)
    if cache_key in amap_cache:
        return amap_cache[cache_key]

    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(f"{AMAP_BASE}/weather/weatherInfo", params={
            "key": _get_key(),
            "city": city,
            "extensions": "all",
        })
        data = resp.json()

    result = _format_weather_result(data)
    amap_cache[cache_key] = result
    return result


def _format_weather_result(data: dict) -> str:
    """格式化天气结果为MCP兼容格式"""
    forecasts = data.get("forecasts", [])
    return str({"forecasts": forecasts})


# ==================== 地理编码 ====================

async def geocode_http(address: str, city: Optional[str] = None) -> str:
    """HTTP直连高德地理编码"""
    cache_key = get_amap_cache_key("geo", address, city or "")
    if cache_key in amap_cache:
        return amap_cache[cache_key]

    params = {"key": _get_key(), "address": address}
    if city:
        params["city"] = city

    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(f"{AMAP_BASE}/geocode/geo", params=params)
        data = resp.json()

    result = str({"return": data.get("geocodes", [])})
    amap_cache[cache_key] = result
    return result
