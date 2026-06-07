"""配置管理模块"""

import os
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings
from dotenv import load_dotenv
from loguru import logger

# 加载环境变量
# 首先尝试加载当前目录的.env
load_dotenv()

# 然后尝试加载HelloAgents的.env(如果存在)
helloagents_env = Path(__file__).parent.parent.parent.parent / "HelloAgents" / ".env"
if helloagents_env.exists():
    load_dotenv(helloagents_env, override=False)  # 不覆盖已有的环境变量


class Settings(BaseSettings):
    """应用配置"""

    # 应用基本配置
    app_name: str = "HelloAgents智能旅行助手"
    app_version: str = "1.0.0"
    debug: bool = False

    # 服务器配置
    host: str = "0.0.0.0"
    port: int = 8000

    # CORS配置 - 使用字符串,在代码中分割
    cors_origins: str = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173,http://127.0.0.1:3000"

    # 高德地图API配置
    amap_api_key: str = ""

    # 搜索 API 配置
    tavily_api_key: str = ""         # Tavily Search API Key（专为AI Agent设计，推荐）
    brave_api_key: str = ""          # Brave Search API Key（备选方案）

    # Unsplash API配置
    unsplash_access_key: str = ""
    unsplash_secret_key: str = ""

    # LLM配置 (从环境变量读取,由HelloAgents管理)
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4"

    # 日志配置
    log_level: str = "INFO"

    # LangSmith 可观测性配置 (NEW)
    langsmith_tracing_v2: str = "false"
    langsmith_api_key: str = ""
    langsmith_project: str = "helloagents-trip-planner"

    # 缓存 TTL 配置
    amap_cache_ttl: int = 3600     # 高德API缓存: 默认1小时
    llm_cache_ttl: int = 86400     # LLM结果缓存: 默认24小时
    hotel_cache_ttl: int = 1800    # 酒店价格缓存: 默认30分钟
    image_cache_ttl: int = 604800  # 图片URL缓存: 默认7天

    # 数据库
    database_url: str = ""  # SQLite URL, 默认 sqlite+aiosqlite:///data/trips.db

    # 检查点持久化
    checkpoint_db_path: str = "data/checkpoints.db"

    # 可观测性
    enable_metrics: bool = False   # 是否启用 Prometheus 指标

    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"  # 忽略额外的环境变量

    def get_cors_origins_list(self) -> List[str]:
        """获取CORS origins列表"""
        return [origin.strip() for origin in self.cors_origins.split(',')]


# 创建全局配置实例
settings = Settings()


def get_settings() -> Settings:
    """获取配置实例"""
    return settings


# 验证必要的配置
def validate_config():
    """验证配置是否完整"""
    errors = []
    warnings = []

    if not settings.amap_api_key:
        errors.append("AMAP_API_KEY未配置")

    # HelloAgentsLLM会自动从LLM_API_KEY读取,不强制要求OPENAI_API_KEY
    llm_api_key = os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY")
    if not llm_api_key:
        warnings.append("LLM_API_KEY或OPENAI_API_KEY未配置,LLM功能可能无法使用")

    if errors:
        error_msg = "配置错误:\n" + "\n".join(f"  - {e}" for e in errors)
        raise ValueError(error_msg)

    if warnings:
        logger.warning("配置警告:")
        for w in warnings:
            logger.warning(f"  - {w}")

    return True


# 打印配置信息(用于调试)
def print_config():
    """打印当前配置(隐藏敏感信息)"""
    logger.info(f"应用名称: {settings.app_name}")
    logger.info(f"版本: {settings.app_version}")
    logger.info(f"服务器: {settings.host}:{settings.port}")
    logger.info(f"高德地图API Key: {'已配置' if settings.amap_api_key else '未配置'}")

    llm_api_key = os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY")
    llm_base_url = os.getenv("LLM_BASE_URL") or settings.openai_base_url
    llm_model = os.getenv("LLM_MODEL_ID") or settings.openai_model

    logger.info(f"LLM API Key: {'已配置' if llm_api_key else '未配置'}")
    logger.info(f"LLM Base URL: {llm_base_url}")
    logger.info(f"LLM Model: {llm_model}")
    logger.info(f"日志级别: {settings.log_level}")

