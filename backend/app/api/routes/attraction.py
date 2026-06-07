"""景点详情 API — Tavily搜索 + 小红书图片"""

import re
import hashlib
import json
from typing import Optional
from fastapi import APIRouter, HTTPException, Query
from loguru import logger
from cachetools import TTLCache

router = APIRouter(prefix="/attraction", tags=["景点详情"])

# 景点详情缓存: 200条, 24小时
_detail_cache: TTLCache = TTLCache(maxsize=200, ttl=86400)


def _cache_key(name: str, city: str) -> str:
    raw = f"{name}|{city}"
    return hashlib.md5(raw.encode()).hexdigest()[:16]


def _parse_detail_from_search(name: str, city: str) -> dict:
    """从 Tavily 搜索结果中提取结构化景点信息"""
    from ...services.tavily_search_service import search_attraction_info

    result = search_attraction_info(name, city)
    answer = result.get("answer", "")
    items = result.get("results", [])

    # 用正则从 AI 摘要和搜索结果中提取字段
    all_text = answer + " " + " ".join(
        f"{r.get('title','')} {r.get('content','')}" for r in items[:5]
    )

    def _extract(pattern: str, default: str = "") -> str:
        m = re.search(pattern, all_text, re.IGNORECASE)
        return m.group(1).strip() if m else default

    return {
        "open_time": _extract(r"开放时间[：:]\s*(.+?)(?:[。，,\n]|$)") or
                     _extract(r"时间[：:]\s*(\d{1,2}:\d{2}\s*[-–—]\s*\d{1,2}:\d{2})") or
                     _extract(r"(?:open|hours)[：:]\s*(.+?)(?:[.\n]|$)", ""),
        "ticket_price": _extract(r"门票[价格]?[：:]\s*(.+?)(?:[。，,\n]|$)") or
                        _extract(r"票价[：:]\s*(.+?)(?:[。，,\n]|$)") or
                        _extract(r"(?:ticket|price)[：:]\s*(.+?)(?:[.\n]|$)", ""),
        "address": _extract(r"地址[：:]\s*(.+?)(?:[。，\n]|$)"),
        "transportation": _extract(r"交通[方式]?[：:]\s*(.+?)(?:[。，\n]|$)") or
                          _extract(r"怎么[去到][：:]\s*(.+?)(?:[。，\n]|$)"),
        "phone": _extract(r"电话[：:]\s*([\d\-\s]+)") or
                 _extract(r"咨询[电话][：:]\s*([\d\-\s]+)"),
        "rating": _extract(r"评分[：:]\s*([\d.]+)") or
                  _extract(r"(\d\.\d)\s*(?:分|/5)", ""),
    }


def _extract_reviews(items: list, max_reviews: int = 5) -> list[dict]:
    """从搜索结果中提取游客评价"""
    reviews = []
    for r in items[:8]:
        content = r.get("content", "")
        title = r.get("title", "")
        # 筛选含有评价关键词的条目
        if any(kw in title + content for kw in ["评价", "体验", "推荐", "攻略", "游记", "review"]):
            reviews.append({
                "title": title,
                "content": content[:300],
                "source": r.get("url", ""),
            })
        if len(reviews) >= max_reviews:
            break
    return reviews


def _extract_tips(items: list) -> list[str]:
    """提取实用贴士"""
    tips = []
    for r in items:
        content = r.get("content", "")
        # 找包含具体建议的句子
        sentences = re.split(r"[。！!]", content)
        for s in sentences:
            s = s.strip()
            if len(s) > 10 and any(kw in s for kw in ["建议", "注意", "提前", "预约", "避", "推荐", "最好", "不要"]):
                if s not in tips:
                    tips.append(s)
        if len(tips) >= 6:
            break
    return tips[:6]


def _get_images(name: str, count: int = 6) -> list[str]:
    """获取景点图片（小红书 → Unsplash降级）"""
    images = []
    try:
        from ...services.xiaohongshu_image_service import get_xiaohongshu_service
        svc = get_xiaohongshu_service()
        for _ in range(min(count + 2, 10)):
            url = svc.get_image_url(name)
            if url and url not in images:
                images.append(url)
            if len(images) >= count:
                break
    except Exception as e:
        logger.warning(f"小红书图片获取失败: {e}，降级到 Unsplash")
        try:
            from ...services.unsplash_service import UnsplashService
            us = UnsplashService()
            imgs = us.search_photos(name, per_page=count)
            images = [img["url"] for img in imgs if img.get("url")]
        except Exception as e2:
            logger.error(f"所有图片源均失败: {e2}")

    return images[:count]


@router.get("/detail")
async def get_attraction_detail(
    name: str = Query(..., description="景点名称"),
    city: str = Query("", description="所在城市"),
):
    """获取景点详细信息（含图片、评价、贴士）

    Args:
        name: 景点名称，如"故宫博物院"
        city: 所在城市（可选），如"北京"
    """
    ck = _cache_key(name, city)
    if ck in _detail_cache:
        logger.debug(f"💾 景点详情缓存命中: {name}")
        return _detail_cache[ck]

    logger.info(f"🔍 查询景点详情: {name} ({city})")

    try:
        detail = _parse_detail_from_search(name, city)
        result = _detail_cache.get(ck)  # 可能已被并行请求填充

        if result is None:
            items = []
            try:
                from ...services.tavily_search_service import search_attraction_info
                r = search_attraction_info(name, city)
                items = r.get("results", [])
            except Exception:
                pass

            # 提取评价和贴士
            reviews = _extract_reviews(items)
            tips = _extract_tips(items)

            # 获取图片（异步耗时操作，先放占位）
            images = _get_images(name, 6)

            result = {
                "success": True,
                "data": {
                    "name": name,
                    "city": city,
                    "open_time": detail.get("open_time", ""),
                    "ticket_price": detail.get("ticket_price", ""),
                    "address": detail.get("address", ""),
                    "transportation": detail.get("transportation", ""),
                    "phone": detail.get("phone", ""),
                    "rating": detail.get("rating", ""),
                    "description": "",
                    "images": images,
                    "reviews": reviews,
                    "tips": tips,
                },
            }
            _detail_cache[ck] = result

        logger.info(f"✅ 景点详情完成: {name} ({len(result['data']['images'])}张图, {len(result['data']['reviews'])}条评价)")
        return result

    except Exception as e:
        logger.error(f"❌ 景点详情查询失败: {e}")
        raise HTTPException(status_code=500, detail=f"查询失败: {str(e)}")
