"""全局状态定义"""

from typing import TypedDict, List, Annotated, Optional
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage


class TripPlannerState(TypedDict):
    """旅行规划图全局状态"""

    # === 输入 ===
    city: str
    start_date: str
    end_date: str
    travel_days: int
    transportation: str
    accommodation: str
    preferences: List[str]
    free_text_input: str

    # === 中间结果（并行节点各自写入） ===
    attraction_results: str
    weather_results: str
    hotel_results: str

    # === 最终输出 ===
    trip_plan: Optional[dict]

    # === 错误 ===
    error: Optional[str]

    # === LLM 对话历史（add_messages 自动累积） ===
    messages: Annotated[List[BaseMessage], add_messages]

    # === 多轮对话 (NEW) ===
    action: str                          # "plan"(初始规划) / "modify"(修改行程)
    modify_request: str                  # 用户的修改指令文本
    conversation_round: int              # 对话轮数: 0=初始, 1-5=修改轮次

    # === 用户偏好记忆 ===
    user_id: Optional[str]               # 用户标识，用于跨会话偏好记忆
