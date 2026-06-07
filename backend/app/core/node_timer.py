"""LangGraph 节点执行耗时装饰器"""

import time
import functools
from loguru import logger


def log_node_time(node_name: str):
    """装饰器: 记录节点执行时间 + 输入输出摘要"""

    def decorator(func):
        @functools.wraps(func)
        def wrapper(state: dict) -> dict:
            start = time.perf_counter()

            # 输入摘要
            city = state.get("city", "?")
            action = state.get("action", "plan")

            logger.info(f"[{node_name}] 开始执行 (city={city}, action={action})")

            try:
                result = func(state)
                elapsed = time.perf_counter() - start

                # 输出摘要
                has_error = result.get("error") if isinstance(result, dict) else None
                if has_error:
                    logger.warning(f"[{node_name}] 完成 ({elapsed:.2f}s) — 错误: {has_error[:80]}")
                else:
                    keys = list(result.keys()) if isinstance(result, dict) else []
                    logger.info(f"[{node_name}] 完成 ({elapsed:.2f}s) — 输出字段: {keys}")

                return result

            except Exception as e:
                elapsed = time.perf_counter() - start
                logger.error(f"[{node_name}] 异常 ({elapsed:.2f}s): {type(e).__name__}: {str(e)[:100]}")
                raise

        return wrapper

    return decorator
