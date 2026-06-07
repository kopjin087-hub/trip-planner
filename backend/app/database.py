"""SQLAlchemy 异步数据库连接 — SQLite + aiosqlite

使用方式:
  from app.database import get_db, init_db
  # startup: await init_db()
  # endpoint: async with get_db() as db: ...
"""

import os
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from loguru import logger

from .config import get_settings


class Base(DeclarativeBase):
    """SQLAlchemy 声明式基类"""


_engine = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def _get_db_path() -> str:
    """获取数据库文件路径（始终使用正斜杠）"""
    settings = get_settings()
    if settings.database_url:
        return settings.database_url.replace("sqlite+aiosqlite:///", "")
    return "data/trips.db"


def get_engine():
    """获取全局数据库引擎（单例）"""
    global _engine
    if _engine is None:
        settings = get_settings()
        db_url = settings.database_url or "sqlite+aiosqlite:///data/trips.db"
        # 确保 data 目录存在（处理 Windows/Unix 路径差异）
        db_path = db_url.replace("sqlite+aiosqlite:///", "").replace("\\", "/")
        parent = os.path.dirname(db_path)
        if parent and not os.path.exists(parent):
            os.makedirs(parent, exist_ok=True)

        _engine = create_async_engine(
            db_url,
            echo=False,
            future=True,
        )
        logger.info(f"数据库引擎已创建: {db_url}")
    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """获取会话工厂"""
    global _session_factory
    if _session_factory is None:
        _session_factory = async_sessionmaker(
            get_engine(),
            class_=AsyncSession,
            expire_on_commit=False,
        )
    return _session_factory


async def init_db():
    """初始化数据库 — 自动创建所有表"""
    engine = get_engine()
    async with engine.begin() as conn:
        # 导入所有模型以确保注册
        import app.models.trip  # noqa: F401
        await conn.run_sync(Base.metadata.create_all)
    logger.info("数据库表创建完成")


async def get_db() -> AsyncSession:
    """获取数据库会话（依赖注入）"""
    factory = get_session_factory()
    async with factory() as session:
        yield session
