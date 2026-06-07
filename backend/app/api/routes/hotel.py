"""酒店详情 API — Tavily搜索 + 小红书图片"""

import re
import hashlib
from fastapi import APIRouter, HTTPException, Query
from loguru import logger
from cachetools import TTLCache

router = APIRouter(prefix="/hotel", tags=["酒店详情"])

_detail_cache: TTLCache = TTLCache(maxsize=200, ttl=86400)


def _cache_key(name: str, city: str) -> str:
    return hashlib.md5(f"{name}|{city}".encode()).hexdigest()[:16]


def _get_images(name: str, city: str, count: int = 5) -> list[str]:
    images = []
    try:
        from ...services.xiaohongshu_image_service import get_xiaohongshu_service
        svc = get_xiaohongshu_service()
        for _ in range(count + 3):
            url = svc.get_image_url(f"{city} {name} 酒店")
            if url and url not in images:
                images.append(url)
            if len(images) >= count:
                break
    except Exception as e:
        logger.warning(f"小红书图片失败: {e}")
    if not images:
        try:
            from ...services.unsplash_service import UnsplashService
            us = UnsplashService()
            imgs = us.search_photos(f"{name} hotel", per_page=count)
            images = [i["url"] for i in imgs if i.get("url")]
        except Exception:
            pass
    return images[:count]


@router.get("/detail")
async def get_hotel_detail(
    name: str = Query(..., description="酒店名称"),
    city: str = Query("", description="所在城市"),
):
    ck = _cache_key(name, city)
    if ck in _detail_cache:
        logger.debug(f"💾 酒店缓存命中: {name}")
        return _detail_cache[ck]

    logger.info(f"🔍 查询酒店: {name} ({city})")

    try:
        from ...services.tavily_search_service import search_attraction_info
        result = search_attraction_info(f"{city} {name} 酒店", city)
        answer = result.get("answer", "")
        items = result.get("results", [])
        all_text = answer + " " + " ".join(f"{r.get('title','')} {r.get('content','')}" for r in items[:5])

        def _extract(pattern: str, default: str = "") -> str:
            m = re.search(pattern, all_text, re.IGNORECASE)
            return m.group(1).strip() if m else default

        # 提取设施
        facilities = re.findall(r"(?:免费)?(?:WiFi|wifi|停车|泳池|健身房|餐厅|早餐|接机|SPA|温泉|洗衣|会议室|商务中心|儿童乐园)", all_text)
        facilities = list(dict.fromkeys(facilities))[:8]  # 去重

        # 提取评价
        reviews = []
        for r in items[:8]:
            content = r.get("content", "")
            if len(content) > 30:
                reviews.append({"title": r.get("title", ""), "content": content[:200],
                                "source": r.get("url", "")})
            if len(reviews) >= 4:
                break

        # 提取价格对比
        prices = []
        for m in re.finditer(r"(?:价格|费用|房价|价位).{0,20}?(\d{2,5})\s*(?:元|块|起)", all_text):
            prices.append(int(m.group(1)))
        price_range = f"¥{min(prices)}-{max(prices)}" if len(prices) >= 2 else \
                      f"¥{prices[0]}起" if prices else ""

        images = _get_images(name, city)

        data = {
            "success": True,
            "data": {
                "name": name,
                "city": city,
                "rating": _extract(r"评分[：:]\s*([\d.]+)") or _extract(r"(\d\.\d)\s*(?:分|/5)", ""),
                "price_range": price_range or _extract(r"价格[范围]?[：:]\s*(.+?)(?:[。\n]|$)"),
                "address": _extract(r"地址[：:]\s*(.+?)(?:[。\n]|$)"),
                "phone": _extract(r"电话[：:]\s*([\d\-]+)"),
                "facilities": facilities,
                "description": answer[:300] if answer else "",
                "images": images,
                "reviews": reviews,
            },
        }
        _detail_cache[ck] = data
        logger.info(f"✅ 酒店详情: {name} ({len(images)}图, {len(reviews)}评)")
        return data

    except Exception as e:
        logger.error(f"❌ 酒店查询失败: {e}")
        raise HTTPException(status_code=500, detail=f"查询失败: {str(e)}")
