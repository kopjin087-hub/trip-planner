"""LangGraph 智能体节点"""

import json
import re
import hashlib
from datetime import datetime, timedelta
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage
from loguru import logger
from .state import TripPlannerState
from .tools import search_attractions, search_hotels, query_weather, search_attraction_info, search_city_news
from ..services.llm_service import get_langchain_llm
from ..models.schemas import TripPlan, DayPlan, Attraction, Meal, WeatherInfo, Location, Hotel
from ..core.node_timer import log_node_time
from ..core.retry import with_llm_retry
from ..core.cache import llm_cache, get_llm_cache_key
from ..core.exceptions import ServiceUnavailableError, ResourceNotFoundError, InvalidRequestError

# ============ Agent 系统提示词 ============

ATTRACTION_AGENT_PROMPT = """你是景点搜索专家。你的任务是根据城市和用户偏好搜索合适的景点。

**工具使用说明:**
- 使用 search_attractions 工具搜索景点
- keywords 参数可以是'历史文化''自然风光''公园''博物馆''美食'等类别
- 必须调用工具获取真实的景点数据，不要编造信息
- 根据用户的偏好选择合适的关键词进行搜索"""

WEATHER_AGENT_PROMPT = """你是天气查询专家。你的任务是查询指定城市的天气信息。

**工具使用说明:**
- 使用 query_weather 工具查询天气
- 必须调用工具获取真实的天气数据，不要编造信息"""

HOTEL_AGENT_PROMPT = """你是酒店推荐专家。你的任务是根据城市和景点位置推荐合适的酒店。

**工具使用说明:**
- 使用 search_hotels 工具搜索酒店
- keywords 参数可以是'酒店''宾馆''经济型酒店''豪华酒店'等
- 必须调用工具获取真实的酒店数据，不要编造信息"""

PLANNER_AGENT_PROMPT = """你是行程规划专家。你的任务是根据景点信息和天气信息，生成详细的旅行计划。

请严格按照以下JSON格式返回旅行计划:
```json
{
  "city": "城市名称",
  "start_date": "YYYY-MM-DD",
  "end_date": "YYYY-MM-DD",
  "days": [
    {
      "date": "YYYY-MM-DD",
      "day_index": 0,
      "description": "第1天行程概述",
      "transportation": "交通方式",
      "accommodation": "住宿类型",
      "hotel": {
        "name": "酒店名称",
        "address": "酒店地址",
        "location": {"longitude": 116.397128, "latitude": 39.916527},
        "price_range": "300-500元",
        "rating": "4.5",
        "distance": "距离景点2公里",
        "type": "经济型酒店",
        "estimated_cost": 400
      },
      "attractions": [
        {
          "name": "景点名称",
          "address": "详细地址",
          "location": {"longitude": 116.397128, "latitude": 39.916527},
          "visit_duration": 120,
          "description": "景点详细描述",
          "category": "景点类别",
          "ticket_price": 60
        }
      ],
      "meals": [
        {"type": "breakfast", "name": "早餐推荐", "description": "早餐描述", "estimated_cost": 30},
        {"type": "lunch", "name": "午餐推荐", "description": "午餐描述", "estimated_cost": 50},
        {"type": "dinner", "name": "晚餐推荐", "description": "晚餐描述", "estimated_cost": 80}
      ]
    }
  ],
  "weather_info": [
    {
      "date": "YYYY-MM-DD",
      "day_weather": "晴",
      "night_weather": "多云",
      "day_temp": 25,
      "night_temp": 15,
      "wind_direction": "南风",
      "wind_power": "1-3级"
    }
  ],
  "overall_suggestions": "总体建议",
  "budget": {
    "total_attractions": 180,
    "total_hotels": 1200,
    "total_meals": 480,
    "total_transportation": 200,
    "total": 2060
  }
}
```

**重要提示:**
1. weather_info 数组必须包含每一天的天气信息
2. 温度必须是纯数字(不要带°C等单位)
3. 每天安排2-3个景点
4. 考虑景点之间的距离和游览时间
5. 每天必须包含早中晚三餐
6. 提供实用的旅行建议
7. 必须包含预算信息:
   - 景点门票价格(ticket_price)
   - 餐饮预估费用(estimated_cost)
   - 酒店预估费用(estimated_cost)
   - 预算汇总(budget)包含各项总费用"""

# [NEW] 多轮对话 — 行程修改 Agent 提示词
MODIFY_AGENT_PROMPT = """你是行程修改专家。你的任务是根据用户的修改要求，调整已有的旅行计划。

**核心原则:**
1. **只修改用户明确要求的部分**，其他所有内容必须保持原样
2. 酒店的经纬度坐标、地址等信息必须与修改后的实际位置匹配
3. 如果修改涉及景点替换，需要同步调整当天的交通路线和餐饮推荐
4. 如果修改涉及日期调整，需要同步更新天气信息
5. 保持预算信息的准确性和一致性

**精确修改规则 (Precise Modification Rules):**
6. 如果用户指定了某一天(如"第二天"、"Day 2"、"第3天")，**只修改那一天**的内容，其他天的行程完全不动
7. 如果用户指定了某个具体景点名称(如"把故宫改成颐和园")，**只替换那个景点**，同一天的其他景点和餐饮推荐保持不变
8. 如果用户要求调整酒店等级(如"换成五星级酒店")，只修改对应天数的 hotel 字段，不要修改景点和餐饮
9. 如果用户要求增减天数(如"增加一天去长城")，在保持原有各天内容不变的前提下，插入或删除天
10. 如果用户要求调整预算，只修改对应费用项，不要改动行程安排
11. 修改中未涉及的所有字段(包括 description, budget 中未涉及项, weather_info, overall_suggestions 等)必须与原始计划**逐字相同**
12. 修改完成后，请在脑中逐天对比原始计划和修改后的计划，确保未明确要求修改的字段完全一致

**修改示例:**
- 用户说"把第二天的故宫改成颐和园"
  → 仅将第2天(days[1])attractions中 name="故宫" 的条目替换为颐和园信息(含坐标)，其他所有内容100%不变
- 用户说"第三天换成五星级豪华酒店"
  → 仅修改第3天(days[2])的hotel字段(type改为"豪华型"，price_range调整)，景点和餐饮不变
- 用户说"在第一天增加一个景山公园"
  → 仅在第1天(days[0])的attractions数组中添加景山公园条目，其他天和其他内容不变
- 用户说"预算减少到1000元"
  → 在保持行程结构不变的前提下，适当调整各费用项的 estimated_cost，使 budget.total ≈ 1000

**输出格式:** 与原始计划完全相同的JSON结构

请严格按照以下JSON格式返回修改后的旅行计划:
```json
{
  "city": "城市名称",
  "start_date": "YYYY-MM-DD",
  "end_date": "YYYY-MM-DD",
  "days": [
    {
      "date": "YYYY-MM-DD",
      "day_index": 0,
      "description": "第1天行程概述",
      "transportation": "交通方式",
      "accommodation": "住宿类型",
      "hotel": {
        "name": "酒店名称",
        "address": "酒店地址",
        "location": {"longitude": 116.397128, "latitude": 39.916527},
        "price_range": "300-500元",
        "rating": "4.5",
        "distance": "距离景点2公里",
        "type": "经济型酒店",
        "estimated_cost": 400
      },
      "attractions": [...],
      "meals": [...]
    }
  ],
  "weather_info": [...],
  "overall_suggestions": "总体建议",
  "budget": {"total_attractions": 180, "total_hotels": 1200, "total_meals": 480, "total_transportation": 200, "total": 2060}
}
```"""


# ============ LLM 调用辅助（含重试和缓存） ============

@with_llm_retry
def _invoke_structured_llm(llm, messages) -> TripPlan | None:
    """带重试的 LLM structured output 调用"""
    structured_llm = llm.with_structured_output(TripPlan, method="json_mode")
    return structured_llm.invoke(messages)


@with_llm_retry
def _invoke_plain_llm(llm, messages):
    """带重试的普通 LLM 调用"""
    return llm.invoke(messages)


def _get_llm_cache_key_for_prompt(prompt: str) -> str:
    """根据prompt内容生成LLM缓存key"""
    hash_input = prompt[:500]  # 用前500字符做hash（足够区分不同规划请求）
    return get_llm_cache_key(hashlib.md5(hash_input.encode()).hexdigest()[:16])


# ============ 节点函数 ============

def _run_tool_node(llm, system_prompt: str, user_message: str, tools: list) -> str:
    """通用工具调用节点: LLM 推理 → 工具执行 → 返回结果"""
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_message)
    ]
    llm_with_tools = llm.bind_tools(tools)
    response = llm_with_tools.invoke(messages)

    tool_outputs = []
    if hasattr(response, "tool_calls") and response.tool_calls:
        tool_map = {t.name: t for t in tools}
        for tool_call in response.tool_calls:
            tool_name = tool_call.get("name", "")
            tool_args = tool_call.get("args", {})
            tool_func = tool_map.get(tool_name)
            if tool_func:
                result = tool_func.invoke(tool_args)
                tool_outputs.append(f"[{tool_name}]\n{result}")
            else:
                tool_outputs.append(f"[{tool_name}] 工具未找到")
    else:
        tool_outputs.append(str(response.content))

    return "\n\n".join(tool_outputs)


@log_node_time("attraction")
def attraction_node(state: TripPlannerState) -> dict:
    """景点搜索节点 — 直接调用工具，跳过LLM推理以加速"""
    try:
        preferences = state.get("preferences", [])
        keywords = preferences[0] if preferences else "景点"
        city = state['city']

        logger.info(f"[attraction] 直接搜索: {city} {keywords}")
        result = search_attractions.invoke({"keywords": keywords, "city": city})
        return {"attraction_results": str(result)}
    except Exception as e:
        logger.error(f"[attraction] 失败: {e}")
        return {"attraction_results": "", "error": f"景点搜索失败: {str(e)}"}


@log_node_time("weather")
def weather_node(state: TripPlannerState) -> dict:
    """天气查询节点 — 直接调用工具，跳过LLM推理以加速"""
    try:
        city = state['city']
        logger.info(f"[weather] 直接查询: {city}")
        result = query_weather.invoke({"city": city})
        return {"weather_results": str(result)}
    except Exception as e:
        logger.error(f"[weather] 失败: {e}")
        return {"weather_results": "", "error": f"天气查询失败: {str(e)}"}


@log_node_time("hotel")
def hotel_node(state: TripPlannerState) -> dict:
    """酒店搜索节点 — 直接调用工具，跳过LLM推理以加速"""
    try:
        accommodation = state.get("accommodation", "酒店")
        city = state['city']
        logger.info(f"[hotel] 直接搜索: {city} {accommodation}")
        result = search_hotels.invoke({"keywords": accommodation, "city": city})
        return {"hotel_results": str(result)}
    except Exception as e:
        logger.error(f"[hotel] 失败: {e}")
        return {"hotel_results": "", "error": f"酒店搜索失败: {str(e)}"}


@log_node_time("planner")
def planner_node(state: TripPlannerState) -> dict:
    """行程汇总节点 — 汇总三个搜索节点结果，生成结构化 TripPlan

    优化: LLM结果缓存24h + 3次LLM重试
    """
    try:
        llm = get_langchain_llm()

        query = f"""请根据以下信息生成{state['city']}的{state['travel_days']}天旅行计划:

**基本信息:**
- 城市: {state['city']}
- 日期: {state['start_date']} 至 {state['end_date']}
- 天数: {state['travel_days']}天
- 交通方式: {state['transportation']}
- 住宿: {state['accommodation']}
- 偏好: {', '.join(state.get('preferences', [])) if state.get('preferences') else '无'}

**景点信息:**
{state.get('attraction_results', '无景点数据')}

**天气信息:**
{state.get('weather_results', '无天气数据')}

**酒店信息:**
{state.get('hotel_results', '无酒店数据')}

**要求:**
1. 每天安排2-3个景点
2. 每天必须包含早中晚三餐
3. 每天推荐一个具体的酒店(从酒店信息中选择)
4. 考虑景点之间的距离和交通方式
5. 返回完整的JSON格式数据
6. 景点的经纬度坐标要真实准确
"""

        free_text = state.get("free_text_input", "")
        if free_text:
            query += f"\n**额外要求:** {free_text}"

        # Tavily 实时搜索增强：城市攻略 + 最新资讯（~2s）
        try:
            # 搜索城市旅游攻略
            guide = search_attraction_info.invoke({
                "attraction_name": f"{state['city']}必去景点",
                "city": state['city'],
            })
            if guide and len(guide) > 50:
                query += f"\n\n**🌐 实时旅游攻略 (Tavily AI 搜索):**\n{guide[:1500]}"
                logger.debug("   (已添加 Tavily 攻略信息)")

            # 搜索最新资讯（天气预警、活动等）
            news = search_city_news.invoke({"city": state['city']})
            if news and len(news) > 30:
                query += f"\n\n**📰 最新资讯 (7天内):**\n{news[:800]}"
                logger.debug("   (已添加 Tavily 新闻资讯)")
        except Exception as e:
            logger.debug(f"   Tavily 搜索跳过 (降级到免费方案): {e}")

        # LLM 缓存检查
        cache_key = _get_llm_cache_key_for_prompt(query)
        if cache_key in llm_cache:
            logger.info("💾 LLM缓存命中 — 跳过LLM调用")
            trip_plan = TripPlan(**llm_cache[cache_key])
            return {"trip_plan": trip_plan.model_dump()}

        messages = [
            SystemMessage(content=PLANNER_AGENT_PROMPT),
            HumanMessage(content=query)
        ]

        logger.info(f"🤖 开始LLM规划调用 (城市={state['city']}, 天数={state['travel_days']})")

        # 策略1: 尝试 structured output（3次重试）
        trip_plan = None
        try:
            trip_plan = _invoke_structured_llm(llm, messages)
            logger.debug("   (使用 structured output)")
        except Exception as e1:
            logger.warning(f"structured output 不可用 ({e1})，降级为 JSON 解析")

        # 策略2: 降级 — 普通 LLM + 手动 JSON 解析（3次重试）
        if trip_plan is None:
            response = _invoke_plain_llm(llm, messages)
            content = response.content if hasattr(response, "content") else str(response)
            logger.info(f"📝 LLM响应长度: {len(content)} 字符")
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if not json_match:
                raise ServiceUnavailableError(
                    message="LLM 返回内容中未找到 JSON",
                    service="llm"
                )
            trip_plan = TripPlan(**json.loads(json_match.group()))
            logger.debug("   (使用 JSON 降级解析)")

        # 缓存结果
        llm_cache[cache_key] = trip_plan.model_dump()
        logger.info(f"✅ 规划完成，已缓存 (city={state['city']}, budget_total={trip_plan.budget.total if trip_plan.budget else 'N/A'})")

        return {"trip_plan": trip_plan.model_dump()}

    except ServiceUnavailableError:
        raise  # 让全局异常处理器处理
    except Exception as e:
        logger.error(f"规划节点失败: {str(e)}")
        return {"error": f"行程汇总失败: {str(e)}"}


def error_node(state: TripPlannerState) -> dict:
    """全局错误处理节点 — 生成兜底计划"""
    fallback = _create_fallback_plan(state)
    return {"trip_plan": fallback}


def _create_fallback_plan(state: TripPlannerState) -> dict:
    """创建备用计划(当 Agent 执行失败时)"""
    city = state.get("city", "未知城市")
    start_date = state.get("start_date", "2025-01-01")
    travel_days = state.get("travel_days", 1)
    transportation = state.get("transportation", "公共交通")
    accommodation = state.get("accommodation", "经济型酒店")

    start = datetime.strptime(start_date, "%Y-%m-%d")

    days = []
    for i in range(travel_days):
        current_date = start + timedelta(days=i)
        day_plan = DayPlan(
            date=current_date.strftime("%Y-%m-%d"),
            day_index=i,
            description=f"第{i+1}天行程",
            transportation=transportation,
            accommodation=accommodation,
            attractions=[
                Attraction(
                    name=f"{city}景点{j+1}",
                    address=f"{city}市",
                    location=Location(longitude=116.4 + i * 0.01 + j * 0.005, latitude=39.9 + i * 0.01 + j * 0.005),
                    visit_duration=120,
                    description=f"这是{city}的著名景点",
                    category="景点"
                )
                for j in range(2)
            ],
            meals=[
                Meal(type="breakfast", name=f"第{i+1}天早餐", description="当地特色早餐"),
                Meal(type="lunch", name=f"第{i+1}天午餐", description="午餐推荐"),
                Meal(type="dinner", name=f"第{i+1}天晚餐", description="晚餐推荐")
            ]
        )
        days.append(day_plan)

    trip_plan = TripPlan(
        city=city,
        start_date=start_date,
        end_date=state.get("end_date", start_date),
        days=days,
        weather_info=[],
        overall_suggestions=f"这是为您规划的{city}{travel_days}日游行程，建议提前查看各景点的开放时间。"
    )

    return trip_plan.model_dump()


# ============ 多轮对话 (NEW) ============

MAX_CONVERSATION_ROUNDS = 5


@log_node_time("modify")
def modify_node(state: TripPlannerState) -> dict:
    """行程修改节点 — 根据用户指令增量修改已有行程计划

    优化: 3次LLM重试 + 自定义异常
    """
    try:
        current_round = state.get("conversation_round", 0)
        if current_round >= MAX_CONVERSATION_ROUNDS:
            raise InvalidRequestError(
                message=f"已达到最大对话轮数({MAX_CONVERSATION_ROUNDS})，请重新生成行程计划"
            )

        existing_plan = state.get("trip_plan")
        if not existing_plan:
            raise ResourceNotFoundError(
                message="没有可修改的行程计划，请先生成计划",
                resource_type="trip_plan"
            )

        modify_request = state.get("modify_request", "")
        if not modify_request.strip():
            raise InvalidRequestError(message="修改要求为空")

        llm = get_langchain_llm()

        plan_json = json.dumps(existing_plan, ensure_ascii=False, indent=2)

        # 提取对话历史（供 LLM 理解上下文）
        messages_history = state.get("messages", [])
        history_text = ""
        if messages_history:
            recent = messages_history[-6:]  # 最近 3 轮对话
            history_text = "\n".join(
                f"[{getattr(m, 'type', 'unknown')}]: {getattr(m, 'content', '')[:200]}"
                for m in recent
            )

        query = f"""以下是当前旅行计划（JSON格式）:

```json
{plan_json}
```

**对话历史:**
{history_text if history_text else "无历史对话"}

**用户的修改要求:**
{modify_request}

**任务:**
请根据用户的修改要求调整上述旅行计划。关键规则:
1. 只修改要求中明确提到的内容，其他所有内容（景点、餐饮、天气、预算等）必须完全保留
2. 如果修改涉及酒店/景点地址变更，必须同步更新对应的经纬度坐标
3. 如果修改导致天数变化，必须同步调整每天的日期
4. 保持 budget 预算汇总与实际各项费用一致
5. 返回完整的 JSON 格式旅行计划
6. 如果用户指定了具体天数(如"第二天")，只修改那一天
7. 如果用户指定了具体景点名，只替换那个景点
8. 修改完成后对比原始计划，逐字段确认未提及的内容确实没有被意外修改
"""

        messages = [
            SystemMessage(content=MODIFY_AGENT_PROMPT),
            HumanMessage(content=query)
        ]

        logger.info(f"🤖 开始LLM修改调用 (轮次={current_round+1}, 修改要求={modify_request[:50]}...)")

        # 策略1: 尝试 structured output（3次重试）
        modified_plan = None
        try:
            modified_plan = _invoke_structured_llm(llm, messages)
            logger.debug("   (使用 structured output)")
        except Exception as e1:
            logger.warning(f"structured output 不可用 ({e1})，降级为普通 JSON 解析")

        # 策略2: 降级 — 普通 LLM 调用 + 手动解析 JSON（3次重试）
        if modified_plan is None:
            response = _invoke_plain_llm(llm, messages)
            content = response.content if hasattr(response, "content") else str(response)
            logger.info(f"📝 LLM响应长度: {len(content)} 字符")
            # 提取 JSON 块
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if not json_match:
                raise ServiceUnavailableError(
                    message="LLM 返回内容中未找到 JSON",
                    service="llm"
                )
            plan_data = json.loads(json_match.group())
            modified_plan = TripPlan(**plan_data)
            logger.debug("   (使用 JSON 降级解析)")

        new_round = current_round + 1
        remaining = MAX_CONVERSATION_ROUNDS - new_round

        logger.info(f"✅ 行程修改成功 (第{new_round}轮，剩余{remaining}轮)")

        return {
            "trip_plan": modified_plan.model_dump(),
            "conversation_round": new_round,
            "modify_request": "",  # 清空，等待下一轮
        }

    except (ServiceUnavailableError, ResourceNotFoundError, InvalidRequestError):
        raise  # 让全局异常处理器处理
    except Exception as e:
        logger.error(f"修改节点失败: {str(e)}")
        raise ServiceUnavailableError(
            message=f"行程修改失败: {str(e)}",
            service="llm"
        )
