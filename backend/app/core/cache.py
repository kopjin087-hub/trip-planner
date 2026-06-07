"""缓存系统 — 基于 cachetools.TTLCache

- amap_cache:    高德API结果缓存 (默认1小时TTL)
- llm_cache:     LLM生成结果缓存 (默认24小时TTL)
- hotel_cache:   酒店价格缓存 (默认30分钟TTL)
- image_cache:   图片URL缓存 (默认7天TTL)
"""

import hashlib
import json
from cachetools import TTLCache

from ..config import get_settings


def _make_cache_key(*args, **kwargs) -> str:
    """基于参数生成缓存 key (SHA256 前16位)"""
    raw = json.dumps({"args": args, "kwargs": kwargs}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def _get_amap_ttl() -> int:
    try:
        return get_settings().amap_cache_ttl
    except Exception:
        return 3600


def _get_llm_ttl() -> int:
    try:
        return get_settings().llm_cache_ttl
    except Exception:
        return 86400


def _get_hotel_ttl() -> int:
    try:
        return get_settings().hotel_cache_ttl
    except Exception:
        return 1800  # 30分钟


def _get_image_ttl() -> int:
    try:
        return get_settings().image_cache_ttl
    except Exception:
        return 604800  # 7天


# ---- 缓存单例 ----

amap_cache: TTLCache = TTLCache(maxsize=500, ttl=_get_amap_ttl())
llm_cache: TTLCache = TTLCache(maxsize=200, ttl=_get_llm_ttl())
hotel_cache: TTLCache = TTLCache(maxsize=200, ttl=_get_hotel_ttl())
image_cache: TTLCache = TTLCache(maxsize=500, ttl=_get_image_ttl())


def cached_amap(func):
    """装饰器: 给高德API调用加TTL缓存"""
    async def wrapper(*args, **kwargs):
        key = _make_cache_key(func.__name__, *args, **kwargs)
        if key in amap_cache:
            return amap_cache[key]
        result = await func(*args, **kwargs) if hasattr(func, '__await__') else func(*args, **kwargs)
        amap_cache[key] = result
        return result
    return wrapper


def get_amap_cache_key(method: str, *args, **kwargs) -> str:
    """为同步调用生成缓存 key"""
    return _make_cache_key(method, *args, **kwargs)


def get_llm_cache_key(prompt_hash: str) -> str:
    """为 LLM 调用生成缓存 key"""
    return f"llm:{prompt_hash}"


def get_hotel_cache_key(city: str, hotel_name: str) -> str:
    """为酒店价格查询生成缓存 key"""
    return _make_cache_key("hotel_price", city, hotel_name)


def get_image_cache_key(keyword: str) -> str:
    """为图片URL查询生成缓存 key"""
    return _make_cache_key("image", keyword)


def clear_all_caches():
    """清空所有缓存（调试/测试用）"""
    amap_cache.clear()
    llm_cache.clear()
    hotel_cache.clear()
    image_cache.clear()
