"""用户旅行偏好持久化存储 — SQLAlchemy 版本"""

from typing import List
from sqlalchemy import select
from loguru import logger
from ..database import get_db

VALID_PREFERENCES = [
    "历史文化", "自然风光", "美食", "购物",
    "休闲度假", "亲子游", "探险", "摄影",
]


async def _get_record(session, user_id: str):
    """在给定 session 中获取用户偏好记录"""
    from ..models.trip import UserPreference
    result = await session.execute(
        select(UserPreference).where(UserPreference.user_id == user_id)
    )
    return result.scalar_one_or_none()


async def _get_or_create(session, user_id: str):
    """在给定 session 中获取或创建用户偏好记录"""
    from ..models.trip import UserPreference
    record = await _get_record(session, user_id)
    if record is None:
        record = UserPreference(user_id=user_id, preferences=[])
        session.add(record)
        await session.commit()
        await session.refresh(record)
    return record


async def get_user_preferences(user_id: str) -> List[str]:
    """获取指定用户的偏好标签"""
    async for session in get_db():
        record = await _get_record(session, user_id)
        if record is None:
            return []
        return [p for p in record.preferences if p in VALID_PREFERENCES]


async def update_user_preferences(user_id: str, preferences: List[str]) -> List[str]:
    """合并模式追加偏好"""
    valid = [p for p in preferences if p in VALID_PREFERENCES]
    async for session in get_db():
        record = await _get_or_create(session, user_id)
        merged = list(dict.fromkeys(list(record.preferences) + valid))
        record.preferences = merged
        await session.commit()
        logger.info(f"用户 {user_id[:8]}... 偏好更新: {merged}")
        return merged


async def set_user_preferences(user_id: str, preferences: List[str]) -> List[str]:
    """覆盖设置用户偏好"""
    valid = [p for p in preferences if p in VALID_PREFERENCES]
    async for session in get_db():
        record = await _get_or_create(session, user_id)
        record.preferences = valid
        await session.commit()
        logger.info(f"用户 {user_id[:8]}... 偏好设置为: {valid}")
        return valid


async def delete_user_preferences(user_id: str) -> bool:
    """删除用户偏好"""
    async for session in get_db():
        record = await _get_record(session, user_id)
        if record is None:
            return False
        await session.delete(record)
        await session.commit()
        logger.info(f"用户 {user_id[:8]}... 偏好已清除")
        return True
