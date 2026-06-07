"""FastAPI主应用"""

import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger
from ..config import get_settings, validate_config, print_config
from ..core.logging_config import setup_logging
from ..core.error_handlers import register_error_handlers
from .routes import trip, poi, user, history, attraction, hotel, map as map_routes

# 获取配置
settings = get_settings()

# 创建FastAPI应用
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="基于HelloAgents框架的智能旅行规划助手API",
    docs_url="/docs",
    redoc_url="/redoc"
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.get_cors_origins_list(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(trip.router, prefix="/api")
app.include_router(poi.router, prefix="/api")
app.include_router(map_routes.router, prefix="/api")
app.include_router(user.router, prefix="/api")
app.include_router(history.router, prefix="/api")
app.include_router(attraction.router, prefix="/api")
app.include_router(hotel.router, prefix="/api")

# 注册全局异常处理器
register_error_handlers(app)


# ---- LangSmith 可观测性 (NEW) ----

def _setup_langsmith():
    """配置 LangSmith 追踪（如果环境变量启用）"""
    if settings.langsmith_tracing_v2.lower() == "true" and settings.langsmith_api_key:
        os.environ["LANGCHAIN_TRACING_V2"] = "true"
        os.environ["LANGCHAIN_API_KEY"] = settings.langsmith_api_key
        os.environ["LANGCHAIN_PROJECT"] = settings.langsmith_project
        logger.info(f"LangSmith 追踪已启用 (project={settings.langsmith_project})")
    else:
        os.environ["LANGCHAIN_TRACING_V2"] = "false"
        logger.info("LangSmith 追踪未启用 (设置 LANGSMITH_TRACING_V2=true 并配置 API Key 以启用)")


@app.on_event("startup")
async def startup_event():
    """应用启动事件"""
    # 初始化日志系统
    setup_logging(settings.log_level)

    logger.info("=" * 50)
    logger.info(f"{settings.app_name} v{settings.app_version} 启动中...")
    logger.info("=" * 50)

    # 打印配置信息（config.py 的 print 暂时保留，兼容旧流程）
    print_config()

    # 验证配置
    try:
        validate_config()
        logger.info("配置验证通过")
    except ValueError as e:
        logger.error(f"配置验证失败: {e}")
        raise

    # 配置可观测性
    _setup_langsmith()

    # 初始化 SqliteSaver 持久化检查点（异步）
    from ..graph.builder import init_memory
    await init_memory()

    # 初始化历史行程数据库
    from ..database import init_db
    await init_db()

    logger.info(f"API文档: http://localhost:8000/docs")
    logger.info("=" * 50)


@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭事件"""
    logger.info("应用正在关闭...")
    from ..graph.builder import close_memory
    await close_memory()


@app.get("/metrics")
async def metrics():
    """Prometheus 指标端点（仅在 ENABLE_METRICS=true 时返回数据）"""
    from ..core.metrics import get_metrics
    from fastapi.responses import PlainTextResponse
    return PlainTextResponse(content=get_metrics(), media_type="text/plain")


@app.get("/")
async def root():
    """根路径"""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "status": "running",
        "docs": "/docs",
        "redoc": "/redoc"
    }


@app.get("/health")
async def health():
    """增强健康检查 — 检查核心服务和外部API连通性"""
    import asyncio
    import httpx

    checks: dict[str, dict] = {}

    # 1. 检查高德API
    if settings.amap_api_key:
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                resp = await client.get(
                    "https://restapi.amap.com/v3/config/district",
                    params={"key": settings.amap_api_key, "keywords": "北京", "subdistrict": 0},
                )
                amap_ok = resp.status_code == 200 and resp.json().get("status") == "1"
            checks["amap_api"] = {
                "status": "ok" if amap_ok else "error",
                "message": "高德地图API正常" if amap_ok else f"高德API返回异常: HTTP {resp.status_code}",
            }
        except Exception as e:
            checks["amap_api"] = {"status": "error", "message": f"高德地图API连接失败: {str(e)}"}
    else:
        checks["amap_api"] = {"status": "disabled", "message": "AMAP_API_KEY未配置"}

    # 2. 检查LLM
    llm_key = os.getenv("LLM_API_KEY") or settings.openai_api_key
    if llm_key:
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                headers = {"Authorization": f"Bearer {llm_key}"}
                base = os.getenv("LLM_BASE_URL") or settings.openai_base_url
                resp = await client.get(f"{base}/models", headers=headers)
                llm_ok = resp.status_code == 200
            checks["llm"] = {
                "status": "ok" if llm_ok else "error",
                "message": "LLM服务正常" if llm_ok else f"LLM返回异常: HTTP {resp.status_code}",
            }
        except Exception as e:
            checks["llm"] = {"status": "error", "message": f"LLM连接失败: {str(e)}"}
    else:
        checks["llm"] = {"status": "disabled", "message": "LLM_API_KEY未配置"}

    # 3. 检查LangGraph图
    try:
        from ..graph.builder import get_trip_graph
        graph = get_trip_graph()
        nodes = list(graph.nodes.keys()) if hasattr(graph, "nodes") else []
        checks["langgraph"] = {
            "status": "ok",
            "message": f"图已编译，节点: {nodes}",
        }
    except Exception as e:
        checks["langgraph"] = {"status": "error", "message": f"图加载失败: {str(e)}"}

    # 4. 检查MCP工具
    try:
        from ..services.amap_service import get_amap_mcp_tool
        mcp = get_amap_mcp_tool()
        tool_count = len(mcp._available_tools) if hasattr(mcp, "_available_tools") else "?"
        checks["mcp"] = {
            "status": "ok",
            "message": f"MCP已初始化，工具数: {tool_count}",
        }
    except Exception as e:
        checks["mcp"] = {"status": "error", "message": f"MCP初始化失败: {str(e)}"}

    # 汇总
    all_ok = all(c["status"] in ("ok", "disabled") for c in checks.values())
    critical_failed = [
        name for name, c in checks.items()
        if c["status"] == "error" and name in ("amap_api", "langgraph")
    ]

    return {
        "status": "healthy" if all_ok and not critical_failed else "degraded",
        "service": settings.app_name,
        "version": settings.app_version,
        "checks": checks,
        "timestamp": __import__("datetime").datetime.now().isoformat(),
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.api.main:app",
        host=settings.host,
        port=settings.port,
        reload=True
    )
