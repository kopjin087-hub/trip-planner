"""LLM服务模块"""

import os
from hello_agents import HelloAgentsLLM
from langchain_openai import ChatOpenAI
from loguru import logger
from ..config import get_settings

# 全局LLM实例（HelloAgents）
_llm_instance = None

# 全局LangChain LLM实例（LangGraph用）
_langchain_llm = None


def get_llm() -> HelloAgentsLLM:
    """
    获取LLM实例(单例模式) — 兼容原有HelloAgents接口

    Returns:
        HelloAgentsLLM实例
    """
    global _llm_instance

    if _llm_instance is None:
        settings = get_settings()

        # HelloAgentsLLM会自动从环境变量读取配置
        # 包括OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL等
        _llm_instance = HelloAgentsLLM()

        logger.info(f"LLM服务初始化成功")
        logger.info(f"   提供商: {_llm_instance.provider}")
        logger.info(f"   模型: {_llm_instance.model}")

    return _llm_instance


def get_langchain_llm() -> ChatOpenAI:
    """
    获取LangChain兼容的LLM实例(单例模式) — LangGraph使用

    Returns:
        ChatOpenAI实例（兼容DeepSeek V4）
    """
    global _langchain_llm

    if _langchain_llm is None:
        _langchain_llm = ChatOpenAI(
            model=os.getenv("LLM_MODEL_ID", "deepseek-chat"),
            api_key=os.getenv("LLM_API_KEY"),
            base_url=os.getenv("LLM_BASE_URL"),
            temperature=0.7,
        )
        logger.info(f"LangChain LLM 初始化成功")
        logger.info(f"   模型: {_langchain_llm.model_name}")
        logger.info(f"   Base URL: {_langchain_llm.openai_api_base}")

    return _langchain_llm


def reset_llm():
    """重置LLM实例(用于测试或重新配置)"""
    global _llm_instance, _langchain_llm
    _llm_instance = None
    _langchain_llm = None

