"""Tavily Search 服务 — 专为 AI Agent 设计的实时搜索

特性:
  - 官方 tavily-python SDK
  - 搜索实时信息: 景点开放时间、门票价格、交通、天气预警、最新活动
  - 深度搜索配置: basic(默认) / advanced
  - 结构化返回: 标题、摘要、链接、发布时间
  - 多级缓存: 搜索结果缓存1小时
  - 自动重试: 3次指数退避
"""

import time
import hashlib
import json
from typing import Optional
from loguru import logger
from cachetools import TTLCache

from ..config import get_settings
from ..core.retry import with_mcp_retry  # 复用已有的重试装饰器

# ---- Tavily 客户端（单例） ----

_tavily_client: Optional["TavilyClient"] = None

# 搜索结果缓存: 500条, 1小时TTL
_search_cache: TTLCache = TTLCache(maxsize=500, ttl=3600)


def _get_cache_key(query: str, search_depth: str, max_results: int) -> str:
    """生成缓存键"""
    raw = f"{query}|{search_depth}|{max_results}"
    return hashlib.md5(raw.encode()).hexdigest()[:16]


def get_tavily_client() -> "TavilyClient":
    """获取 Tavily 客户端（单例）"""
    global _tavily_client
    if _tavily_client is None:
        from tavily import TavilyClient
        settings = get_settings()
        api_key = settings.tavily_api_key
        if not api_key:
            raise ValueError(
                "Tavily API Key 未配置。请在 .env 中设置 TAVILY_API_KEY。"
                "\n免费注册: https://tavily.com/"
            )
        _tavily_client = TavilyClient(api_key=api_key)
        logger.info("Tavily 搜索客户端初始化成功")
    return _tavily_client


# ---- 重试包装 ----

@with_mcp_retry
def _search_with_retry(client: "TavilyClient", **kwargs) -> dict:
    """带重试的搜索调用（3次，指数退避1s→2s→4s）"""
    return client.search(**kwargs)


# ---- 公共 API ----

def search_travel_info(
    query: str,
    search_depth: str = "basic",
    max_results: int = 5,
    include_answer: bool = True,
    include_raw_content: bool = False,
    topic: str = "general",
    days: int = 30,
) -> dict:
    """搜索旅行相关信息（景点、攻略、交通、天气、活动等）

    Args:
        query:            搜索关键词（中文/英文均可）
        search_depth:     搜索深度 — "basic"(快速,默认) / "advanced"(深度)
        max_results:      最大返回结果数 (1-20)
        include_answer:   是否包含 AI 生成的答案摘要
        include_raw_content: 是否包含原始网页内容
        topic:            搜索主题 — "general"(通用) / "news"(新闻)
        days:             时间范围（天），仅 topic="news" 时生效

    Returns:
        {
            "answer": "AI 生成的答案摘要（可选）",
            "results": [{"title": "...", "url": "...", "content": "...", "score": 0.9, "published_date": "..."}],
            "search_time": 0.85,
            "source": "tavily"
        }
    """
    cache_key = _get_cache_key(query, search_depth, max_results)
    if cache_key in _search_cache:
        logger.debug(f"💾 Tavily 缓存命中: {query[:50]}...")
        return _search_cache[cache_key]

    logger.info(f"🔍 Tavily 搜索: {query[:60]}... (depth={search_depth})")
    start = time.perf_counter()

    try:
        client = get_tavily_client()
        raw = _search_with_retry(
            client,
            query=query,
            search_depth=search_depth,
            topic=topic,
            max_results=max_results,
            include_answer=include_answer,
            include_raw_content=include_raw_content,
            days=days if topic == "news" else 30,
        )

        elapsed = time.perf_counter() - start

        # 构造结构化结果
        result = {
            "answer": raw.get("answer", ""),
            "results": [
                {
                    "title": r.get("title", ""),
                    "url": r.get("url", ""),
                    "content": r.get("content", ""),
                    "score": round(r.get("score", 0), 2),
                    "published_date": r.get("published_date", ""),
                }
                for r in raw.get("results", [])
            ],
            "search_time": round(elapsed, 2),
            "source": "tavily",
        }

        # 缓存结果
        _search_cache[cache_key] = result
        logger.info(f"✅ Tavily 搜索完成 ({len(result['results'])}条结果, {elapsed:.2f}s)")

        return result

    except Exception as e:
        elapsed = time.perf_counter() - start
        logger.error(f"❌ Tavily 搜索失败 ({elapsed:.2f}s): {e}")
        raise


def search_attraction_info(attraction_name: str, city: str = "") -> dict:
    """搜索景点详细信息（开放时间、门票、攻略、评价）

    Args:
        attraction_name: 景点名称，如"故宫博物院"
        city: 所在城市（可选），如"北京"

    Returns:
        结构化搜索结果
    """
    if city:
        query = f"{city} {attraction_name} 开放时间 门票价格 游玩攻略 最新公告"
    else:
        query = f"{attraction_name} 开放时间 门票价格 游玩攻略"

    return search_travel_info(query, search_depth="advanced", max_results=5, include_answer=True)


def search_travel_news(city: str, days: int = 7) -> dict:
    """搜索城市的最新旅行资讯（活动、天气预警、交通管制等）

    Args:
        city: 城市名称
        days: 时间范围（天）

    Returns:
        结构化搜索结果
    """
    query = f"{city} 旅游 最新活动 天气预警 交通管制 景区公告"
    return search_travel_info(
        query,
        search_depth="basic",
        topic="news",
        days=days,
        max_results=5,
        include_answer=False,
    )


def clear_tavily_cache():
    """清空搜索缓存（调试用）"""
    _search_cache.clear()
    logger.info("Tavily 搜索缓存已清空")
