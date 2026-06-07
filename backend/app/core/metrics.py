"""Prometheus 指标监控（可选，通过 ENABLE_METRICS=true 启用）

指标定义:
  - trip_plan_requests_total: 行程规划请求总数（按状态分）
  - trip_plan_duration_seconds: 行程规划耗时分布
  - node_execution_duration_seconds: 各节点执行耗时
  - tool_call_errors_total: 工具调用错误总数
"""

from loguru import logger

METRICS_ENABLED = False

try:
    from prometheus_client import Counter, Histogram, generate_latest, REGISTRY

    trip_plan_requests = Counter(
        "trip_plan_requests_total",
        "行程规划请求总数",
        ["status"],  # success, error, degraded
    )

    trip_plan_duration = Histogram(
        "trip_plan_duration_seconds",
        "行程规划耗时（秒）",
        buckets=[1, 2, 5, 10, 15, 30, 60, 120],
    )

    node_execution_duration = Histogram(
        "node_execution_duration_seconds",
        "节点执行耗时（秒）",
        ["node"],  # attraction, weather, hotel, planner, modify
        buckets=[0.1, 0.5, 1, 2, 5, 10, 30, 60],
    )

    tool_call_errors = Counter(
        "tool_call_errors_total",
        "工具调用错误总数",
        ["tool"],  # amap_http, amap_mcp, llm_structured, llm_plain
    )

    METRICS_ENABLED = True
    logger.info("Prometheus 指标已启用")

except ImportError:
    logger.info("prometheus_client 未安装，指标不可用（pip install prometheus_client）")


def get_metrics():
    """生成 Prometheus 指标文本"""
    if not METRICS_ENABLED:
        return "prometheus_client not installed\n"
    return generate_latest(REGISTRY)


def record_request(status: str):
    """记录一次行程规划请求"""
    if METRICS_ENABLED:
        trip_plan_requests.labels(status=status).inc()


def record_duration(seconds: float):
    """记录行程规划耗时"""
    if METRICS_ENABLED:
        trip_plan_duration.observe(seconds)


def record_node_duration(node: str, seconds: float):
    """记录节点执行耗时"""
    if METRICS_ENABLED:
        node_execution_duration.labels(node=node).observe(seconds)


def record_tool_error(tool: str):
    """记录工具调用错误"""
    if METRICS_ENABLED:
        tool_call_errors.labels(tool=tool).inc()
