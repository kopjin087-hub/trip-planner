"""数据库模型 — TripRecord + UserPreference"""

import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Integer, JSON
from sqlalchemy.orm import Mapped, mapped_column
from ..database import Base


class TripRecord(Base):
    """历史行程记录"""

    __tablename__ = "trip_history"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    thread_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    city: Mapped[str] = mapped_column(String(50), default="")
    start_date: Mapped[str] = mapped_column(String(20), default="")
    end_date: Mapped[str] = mapped_column(String(20), default="")
    days: Mapped[int] = mapped_column(Integer, default=0)
    trip_plan: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[str] = mapped_column(
        String(30),
        default=lambda: datetime.now(timezone.utc).isoformat(),
    )
    updated_at: Mapped[str] = mapped_column(
        String(30),
        default=lambda: datetime.now(timezone.utc).isoformat(),
        onupdate=lambda: datetime.now(timezone.utc).isoformat(),
    )

    def to_dict(self) -> dict:
        """转为前端可用的字典"""
        return {
            "id": self.id,
            "thread_id": self.thread_id,
            "city": self.city,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "days": self.days,
            "trip_plan": self.trip_plan,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


class UserPreference(Base):
    """用户旅行偏好"""

    __tablename__ = "user_preferences"

    user_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    preferences: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[str] = mapped_column(
        String(30),
        default=lambda: datetime.now(timezone.utc).isoformat(),
    )
    updated_at: Mapped[str] = mapped_column(
        String(30),
        default=lambda: datetime.now(timezone.utc).isoformat(),
        onupdate=lambda: datetime.now(timezone.utc).isoformat(),
    )
