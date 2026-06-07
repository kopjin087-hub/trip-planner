"""重试机制 — 基于 tenacity

- MCP 工具调用: 3次重试, 指数退避 (1s→2s→4s)
- LLM 调用:      3次重试, 指数退避 (2s→4s→8s)
- HTTP 调用:     3次重试, 指数退避 (1s→2s→4s)
"""

import functools
from loguru import logger
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log,
)


# 可重试的异常类型
RETRYABLE_EXCEPTIONS = (
    ConnectionError,
    TimeoutError,
    OSError,
)


def is_retryable(exception: Exception) -> bool:
    """判断异常是否可重试（排除参数错误等不可重试的错误）"""
    # 不重试 ValueError / TypeError / HTTP 4xx
    if isinstance(exception, (ValueError, TypeError, AttributeError)):
        return False
    error_str = str(exception).lower()
    non_retryable_keywords = [
        "invalid", "unauthorized", "forbidden", "not found",
        "invalid_params", "invalid_request_error",
    ]
    for kw in non_retryable_keywords:
        if kw in error_str:
            return False
    return True


# ---- 重试装饰器 ----

mcp_retry = retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    retry=retry_if_exception_type(RETRYABLE_EXCEPTIONS),
    before_sleep=before_sleep_log(logger, "WARNING"),
    reraise=True,
)


def with_mcp_retry(func):
    """MCP工具调用重试: 3次, 指数退避1s→2s→4s"""
    decorated = retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type(RETRYABLE_EXCEPTIONS),
        before_sleep=before_sleep_log(logger, "WARNING"),
        reraise=True,
    )(func)

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return decorated(*args, **kwargs)
        except Exception as e:
            if not is_retryable(e):
                raise
            raise
    return wrapper


def with_llm_retry(func):
    """LLM调用重试: 3次, 指数退避2s→4s→8s"""
    decorated = retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=2, min=2, max=20),
        retry=retry_if_exception_type(RETRYABLE_EXCEPTIONS),
        before_sleep=before_sleep_log(logger, "WARNING"),
        reraise=True,
    )(func)

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return decorated(*args, **kwargs)
        except Exception as e:
            if not is_retryable(e):
                raise
            raise
    return wrapper
