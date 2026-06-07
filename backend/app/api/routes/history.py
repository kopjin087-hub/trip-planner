"""历史行程 CRUD API"""

from typing import List
from fastapi import APIRouter, HTTPException
from sqlalchemy import select, desc, delete
from loguru import logger

from ...database import get_db
from ...models.trip import TripRecord

router = APIRouter(prefix="/history", tags=["历史行程"])


async def _save_trip(trip_plan: dict, thread_id: str) -> TripRecord:
    """保存行程到数据库（内部使用）"""
    record = TripRecord(
        thread_id=thread_id,
        city=trip_plan.get("city", ""),
        start_date=trip_plan.get("start_date", ""),
        end_date=trip_plan.get("end_date", ""),
        days=len(trip_plan.get("days", [])),
        trip_plan=trip_plan,
    )
    async for session in get_db():
        session.add(record)
        await session.commit()
        await session.refresh(record)
        logger.info(f"行程已保存: id={record.id} city={record.city} days={record.days}")
        return record


@router.post("")
async def save_history(data: dict):
    """保存新的行程到历史记录

    Request body:
        {"thread_id": "...", "trip_plan": {...}}
    """
    trip_plan = data.get("trip_plan")
    thread_id = data.get("thread_id", "")
    if not trip_plan:
        raise HTTPException(status_code=400, detail="缺少 trip_plan 数据")
    record = await _save_trip(trip_plan, thread_id)
    return {"success": True, "message": "行程已保存", "data": record.to_dict()}


@router.get("")
async def list_history():
    """获取所有历史行程（按创建时间倒序）"""
    async for session in get_db():
        result = await session.execute(
            select(TripRecord).order_by(desc(TripRecord.created_at)).limit(50)
        )
        records = result.scalars().all()
        return {
            "success": True,
            "data": [r.to_dict() for r in records],
            "count": len(records),
        }


@router.get("/{trip_id}")
async def get_history(trip_id: str):
    """获取单个行程详情"""
    async for session in get_db():
        result = await session.execute(
            select(TripRecord).where(TripRecord.id == trip_id)
        )
        record = result.scalar_one_or_none()
        if record is None:
            raise HTTPException(status_code=404, detail="行程不存在")
        return {"success": True, "data": record.to_dict()}


@router.delete("/{trip_id}")
async def delete_history(trip_id: str):
    """删除指定行程"""
    async for session in get_db():
        result = await session.execute(
            select(TripRecord).where(TripRecord.id == trip_id)
        )
        record = result.scalar_one_or_none()
        if record is None:
            raise HTTPException(status_code=404, detail="行程不存在")
        await session.execute(delete(TripRecord).where(TripRecord.id == trip_id))
        await session.commit()
        logger.info(f"行程已删除: id={trip_id}")
        return {"success": True, "message": "行程已删除"}
