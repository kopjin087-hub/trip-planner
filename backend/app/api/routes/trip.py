"""旅行规划API路由"""

import json
import uuid
import traceback
from typing import AsyncGenerator
from loguru import logger

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse

from ...models.schemas import (
    TripRequest,
    TripPlanResponse,
    ModifyTripRequest,   # [NEW]
    ModifyTripResponse,   # [NEW]
    ErrorResponse,
    TripPlan,
)
from ...graph.builder import get_trip_graph
from ...graph.state import TripPlannerState

router = APIRouter(prefix="/trip", tags=["旅行规划"])


async def _build_initial_state(request: TripRequest) -> dict:
    """根据请求构建图的初始状态（含偏好自动合并）"""
    # 合并用户历史偏好与本次请求偏好
    merged_prefs = list(request.preferences)
    if request.user_id:
        from ...core.user_preferences import get_user_preferences
        saved_prefs = await get_user_preferences(request.user_id)
        if saved_prefs:
            for p in saved_prefs:
                if p not in merged_prefs:
                    merged_prefs.append(p)
            logger.info(f"用户 {request.user_id[:8]}... 已合并历史偏好: {saved_prefs}")

    return {
        "city": request.city,
        "start_date": request.start_date,
        "end_date": request.end_date,
        "travel_days": request.travel_days,
        "transportation": request.transportation,
        "accommodation": request.accommodation,
        "preferences": merged_prefs,
        "free_text_input": request.free_text_input or "",
        "attraction_results": "",
        "weather_results": "",
        "hotel_results": "",
        "trip_plan": None,
        "error": None,
        "messages": [],
        # [NEW] 多轮对话字段
        "action": "plan",
        "modify_request": "",
        "conversation_round": 0,
        # 用户偏好记忆
        "user_id": request.user_id,
    }


@router.post(
    "/plan",
    response_model=TripPlanResponse,
    summary="生成旅行计划 (LangGraph + MemorySaver)",
    description="使用 LangGraph 多智能体并行架构生成详细的旅行计划。传入 thread_id 可复用已有对话上下文。",
)
async def plan_trip(request: TripRequest):
    """
    生成旅行计划

    Args:
        request: 旅行请求参数（可选 thread_id，不传自动生成）

    Returns:
        旅行计划响应（含 thread_id，用于后续修改）
    """
    try:
        # [NEW] thread_id: 未传则自动生成
        thread_id = request.thread_id or str(uuid.uuid4())

        logger.info("=" * 50)
        logger.info(f"收到旅行规划请求:")
        logger.info(f"   城市: {request.city}")
        logger.info(f"   日期: {request.start_date} - {request.end_date}")
        logger.info(f"   天数: {request.travel_days}")
        logger.info(f"   线程ID: {thread_id}")
        logger.info(f"   引擎: LangGraph (并行多智能体 + MemorySaver)")
        logger.info("=" * 50)

        graph = get_trip_graph()
        initial_state = await _build_initial_state(request)

        logger.info("开始执行 LangGraph 旅行规划...")
        config = {"configurable": {"thread_id": thread_id}}
        final_state = await graph.ainvoke(initial_state, config)

        trip_plan_data = final_state.get("trip_plan")
        if trip_plan_data is None:
            raise ValueError("图执行完成但未生成旅行计划")

        trip_plan = TripPlan(**trip_plan_data)

        # 保存用户偏好（用于下次自动应用）
        if request.user_id:
            from ...core.user_preferences import update_user_preferences
            used_prefs = final_state.get("preferences", [])
            if used_prefs:
                await update_user_preferences(request.user_id, used_prefs)

        # 保存到历史数据库
        try:
            from ..routes.history import _save_trip
            await _save_trip(trip_plan_data, thread_id)
        except Exception as e:
            logger.warning(f"保存历史行程失败（非致命）: {e}")

        logger.info(f"旅行计划生成成功 (thread: {thread_id})\n")

        return TripPlanResponse(
            success=True,
            message="旅行计划生成成功",
            data=trip_plan,
            thread_id=thread_id,
        )

    except Exception as e:
        logger.error(f"生成旅行计划失败: {str(e)}")
        logger.opt(exception=e).error("堆栈跟踪:")
        raise HTTPException(
            status_code=500,
            detail=f"生成旅行计划失败: {str(e)}",
        )


# [NEW] 多轮对话 — 修改行程端点
MAX_MODIFY_ROUNDS = 5


@router.post(
    "/modify",
    response_model=ModifyTripResponse,
    summary="修改已有行程 (多轮对话)",
    description="基于 thread_id 修改已生成的旅行计划。只修改用户指定的部分，其余保留。最多支持5轮修改。",
)
async def modify_trip(request: ModifyTripRequest):
    """
    修改已有的旅行计划（多轮对话）

    Args:
        request: 修改请求（thread_id + modify_request）

    Returns:
        修改后的旅行计划响应
    """
    try:
        logger.info("=" * 50)
        logger.info(f"收到行程修改请求:")
        logger.info(f"   线程ID: {request.thread_id}")
        logger.info(f"   修改要求: {request.modify_request[:100]}...")
        logger.info("=" * 50)

        graph = get_trip_graph()
        config = {"configurable": {"thread_id": request.thread_id}}

        # 先获取当前状态（读取已有 checkpoint）
        current_state = await graph.aget_state(config)
        if current_state is None or current_state.values is None:
            raise HTTPException(
                status_code=404,
                detail=f"未找到线程 {request.thread_id} 的对话记录，请先生成行程计划"
            )

        existing = current_state.values
        current_round = existing.get("conversation_round", 0)

        if current_round >= MAX_MODIFY_ROUNDS:
            return ModifyTripResponse(
                success=False,
                message=f"已达到最大修改轮数({MAX_MODIFY_ROUNDS})，请重新生成行程计划",
                data=TripPlan(**existing["trip_plan"]) if existing.get("trip_plan") else None,
                thread_id=request.thread_id,
                conversation_round=current_round,
                remaining_rounds=0,
            )

        # 构建修改状态（保留原有搜索数据 + 新修改指令）
        modify_state = {
            "action": "modify",
            "modify_request": request.modify_request,
            "conversation_round": current_round,
            # 保留原有数据（MemorySaver 会从 checkpoint 恢复，这里填充默认值）
            "city": existing.get("city", ""),
            "start_date": existing.get("start_date", ""),
            "end_date": existing.get("end_date", ""),
            "travel_days": existing.get("travel_days", 1),
            "transportation": existing.get("transportation", ""),
            "accommodation": existing.get("accommodation", ""),
            "preferences": existing.get("preferences", []),
            "free_text_input": existing.get("free_text_input", ""),
            "attraction_results": existing.get("attraction_results", ""),
            "weather_results": existing.get("weather_results", ""),
            "hotel_results": existing.get("hotel_results", ""),
            "trip_plan": existing.get("trip_plan"),
            "error": None,
            "messages": [],
            "user_id": request.user_id or existing.get("user_id"),
        }

        logger.info("开始执行行程修改...")
        final_state = await graph.ainvoke(modify_state, config)

        error = final_state.get("error")
        if error:
            return ModifyTripResponse(
                success=False,
                message=error,
                data=TripPlan(**final_state["trip_plan"]) if final_state.get("trip_plan") else None,
                thread_id=request.thread_id,
                conversation_round=final_state.get("conversation_round", current_round),
                remaining_rounds=MAX_MODIFY_ROUNDS - final_state.get("conversation_round", current_round),
            )

        trip_plan_data = final_state.get("trip_plan")
        if trip_plan_data is None:
            raise ValueError("修改完成但未生成旅行计划")

        trip_plan = TripPlan(**trip_plan_data)
        new_round = final_state.get("conversation_round", current_round + 1)
        remaining = MAX_MODIFY_ROUNDS - new_round

        logger.info(f"行程修改成功 (第{new_round}轮，剩余{remaining}轮)\n")

        return ModifyTripResponse(
            success=True,
            message=f"行程修改成功 (第{new_round}轮修改)",
            data=trip_plan,
            thread_id=request.thread_id,
            conversation_round=new_round,
            remaining_rounds=remaining,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"行程修改失败: {str(e)}")
        logger.opt(exception=e).error("堆栈跟踪:")
        raise HTTPException(
            status_code=500,
            detail=f"行程修改失败: {str(e)}",
        )


@router.post(
    "/plan/stream",
    summary="生成旅行计划 (SSE 流式)",
    description="使用标准 SSE 格式流式输出。data: 前缀 + \\n\\n 结尾，含心跳和完成标志。",
)
async def plan_trip_stream(request: TripRequest):
    """
    流式生成旅行计划 — 严格遵循 SSE 标准

    格式: data: {"type": "...", ...}\n\n
    类型: ping(心跳) | status | chunk | result | done | error
    """
    import asyncio

    async def event_generator():
        thread_id = str(uuid.uuid4())
        heartbeat_task = None
        heartbeat_active = True

        def _sse(msg: dict) -> str:
            """将 dict 格式化为标准 SSE 数据行"""
            return f"data: {json.dumps(msg, ensure_ascii=False)}\n\n"

        async def _send_heartbeat():
            """每 5 秒发送心跳，防止浏览器断开"""
            while heartbeat_active:
                await asyncio.sleep(5)
                if heartbeat_active:
                    yield _sse({"type": "ping"})

        try:
            logger.info(f"收到流式旅行规划请求: {request.city} (thread={thread_id})")

            graph = get_trip_graph()
            initial_state = await _build_initial_state(request)

            # 发送开始状态
            yield _sse({"type": "status", "node": "start", "status": "started",
                         "message": f"开始规划{request.city}旅行", "thread_id": thread_id})

            config = {"configurable": {"thread_id": thread_id}}

            async for event in graph.astream_events(initial_state, config=config, version="v2"):
                # 检测客户端断开
                if hasattr(request, 'is_disconnected') and await request.is_disconnected():
                    logger.warning("客户端已断开，中止流式生成")
                    heartbeat_active = False
                    return

                kind = event.get("event", "")

                if kind == "on_chain_start":
                    node_name = event.get("name", "")
                    if node_name in ("attraction", "weather", "hotel", "planner"):
                        yield _sse({"type": "status", "node": node_name, "status": "started"})

                elif kind == "on_chain_end":
                    node_name = event.get("name", "")
                    output = event.get("data", {}).get("output", {})
                    if node_name in ("attraction", "weather", "hotel"):
                        yield _sse({"type": "status", "node": node_name, "status": "completed"})
                    elif node_name in ("planner", "error_handler"):
                        trip_plan_data = output.get("trip_plan") or output
                        if isinstance(trip_plan_data, dict) and "city" in trip_plan_data:
                            trip_plan_data["thread_id"] = thread_id
                            yield _sse({"type": "result", "data": trip_plan_data})

                elif kind == "on_chat_model_stream":
                    chunk = event.get("data", {}).get("chunk")
                    if chunk and hasattr(chunk, "content") and chunk.content:
                        yield _sse({"type": "chunk", "content": chunk.content})

            # 发送完成标志
            yield _sse({"type": "done"})
            heartbeat_active = False
            logger.info("流式旅行规划完成")

        except Exception as e:
            logger.error(f"流式规划失败: {str(e)}")
            logger.opt(exception=e).error("堆栈跟踪:")
            yield _sse({"type": "error", "message": f"规划失败: {str(e)}"})
            yield _sse({"type": "done"})
            heartbeat_active = False

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get(
    "/health",
    summary="健康检查",
    description="检查旅行规划服务是否正常"
)
async def health_check():
    """健康检查"""
    try:
        graph = get_trip_graph()
        nodes = list(graph.nodes.keys()) if hasattr(graph, "nodes") else []

        return {
            "status": "healthy",
            "service": "trip-planner",
            "engine": "LangGraph",
            "nodes": nodes,
        }
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=f"服务不可用: {str(e)}"
        )
