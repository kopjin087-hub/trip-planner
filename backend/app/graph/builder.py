"""LangGraph 图构建与执行入口"""

import os
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver  # 持久化检查点（异步）
from loguru import logger
from .state import TripPlannerState
from .nodes import (
    attraction_node,
    weather_node,
    hotel_node,
    planner_node,
    error_node,
    modify_node,  # [NEW] 多轮对话修改节点
)


def _route_after_planner(state: TripPlannerState) -> str:
    """规划节点后的路由: 有错误 → error_handler, 成功 → END"""
    if state.get("error"):
        return "error_handler"
    return "success"


def _route_from_start(state: TripPlannerState) -> list:
    """START 节点路由 (NEW): 根据 action 决定走修改流程还是新建流程

    - "modify" → 直接进入修改节点
    - "plan"   → 并行 fan-out 到三个搜索节点
    """
    action = state.get("action", "plan")
    if action == "modify":
        return ["modify"]
    return ["attraction", "weather", "hotel"]


def build_trip_graph() -> StateGraph:
    """构建旅行规划 LangGraph 图

    图结构:
        START → action判断
          ├─ "plan"   → (attraction ‖ weather ‖ hotel) → planner → END
          │                                                      ↓ (error)
          │                                                 error_handler → END
          └─ "modify" → modify_node → END
    """
    builder = StateGraph(TripPlannerState)

    # 注册节点
    builder.add_node("attraction", attraction_node)
    builder.add_node("weather", weather_node)
    builder.add_node("hotel", hotel_node)
    builder.add_node("planner", planner_node)
    builder.add_node("error_handler", error_node)
    builder.add_node("modify", modify_node)  # [NEW] 多轮对话修改节点

    # START → 条件路由 (NEW):
    #   "plan" 时返回 ["attraction", "weather", "hotel"]，实现三路并行 fan-out
    #   "modify" 时返回 ["modify"]，跳过搜索直接修改
    builder.add_conditional_edges(
        START,
        _route_from_start,
        ["attraction", "weather", "hotel", "modify"]
    )

    # 三个搜索节点都完成 → planner（自动等待所有上游节点）
    builder.add_edge("attraction", "planner")
    builder.add_edge("weather", "planner")
    builder.add_edge("hotel", "planner")

    # planner → 条件路由（成功→END, 失败→error_handler）
    builder.add_conditional_edges(
        "planner",
        _route_after_planner,
        {
            "success": END,
            "error_handler": "error_handler"
        }
    )

    # error_handler → END
    builder.add_edge("error_handler", END)

    # modify_node → END (NEW)
    builder.add_edge("modify", END)

    logger.info("LangGraph 旅行规划图构建完成")
    logger.info("  新建流程: START → (attraction ‖ weather ‖ hotel) → planner → END")
    logger.info("  修改流程: START → modify → END (MemorySaver)")

    return builder  # 返回未编译的 builder，由 get_trip_graph() 统一编译并注入 checkpointer


# ---- 全局图实例（单例） ----

_trip_graph = None
_memory: AsyncSqliteSaver | None = None  # 持久化 AsyncSqliteSaver 实例
_memory_cm = None  # AsyncSqliteSaver 异步上下文管理器


def get_memory() -> AsyncSqliteSaver:
    """获取 AsyncSqliteSaver 实例（持久化到 SQLite）

    必须在 init_memory() 之后调用。
    支持异步方法(aget_tuple/aput)，与 graph.ainvoke() 兼容。
    """
    global _memory
    if _memory is None:
        raise RuntimeError("AsyncSqliteSaver 尚未初始化，请先调用 init_memory()")
    return _memory


async def init_memory():
    """初始化 AsyncSqliteSaver（在 FastAPI startup 中调用）

    AsyncSqliteSaver.from_conn_string 是一个异步上下文管理器，
    需要 await __aenter__() 后才能使用。
    """
    global _memory, _memory_cm
    from ..config import get_settings
    settings = get_settings()
    db_path = settings.checkpoint_db_path
    parent = os.path.dirname(db_path)
    if parent and not os.path.exists(parent):
        os.makedirs(parent, exist_ok=True)
        logger.info(f"创建检查点数据库目录: {parent}")
    _memory_cm = AsyncSqliteSaver.from_conn_string(db_path)
    _memory = await _memory_cm.__aenter__()
    logger.info(f"AsyncSqliteSaver 已初始化 (db={db_path})")


async def close_memory():
    """关闭 AsyncSqliteSaver（在 FastAPI shutdown 中调用）"""
    global _memory, _memory_cm
    if _memory_cm is not None:
        await _memory_cm.__aexit__(None, None, None)
        _memory = None
        _memory_cm = None
        logger.info("AsyncSqliteSaver 已关闭")


def get_trip_graph() -> StateGraph:
    """获取编译后的旅行规划图（单例模式，含 MemorySaver checkpointer）"""
    global _trip_graph
    if _trip_graph is None:
        _trip_graph = build_trip_graph().compile(checkpointer=get_memory())
    return _trip_graph
