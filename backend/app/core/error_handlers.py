"""FastAPI 统一异常处理 — 保证所有接口返回一致格式

错误响应格式:
    {
        "success": false,
        "error": {
            "code": "ERROR_CODE",
            "message": "用户可读的错误描述"
        }
    }
"""

import traceback
from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
from loguru import logger

from .exceptions import AppError


def register_error_handlers(app):
    """向 FastAPI app 注册全局异常处理器"""

    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError):
        logger.warning(f"应用异常 [{exc.code}]: {exc.message}")
        return JSONResponse(
            status_code=_code_to_status(exc.code),
            content={
                "success": False,
                "error": {"code": exc.code, "message": exc.message},
            },
        )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        logger.warning(f"HTTP异常 {exc.status_code}: {exc.detail}")
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "success": False,
                "error": {
                    "code": _status_to_code(exc.status_code),
                    "message": str(exc.detail),
                },
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        logger.error(f"未处理异常: {type(exc).__name__}: {str(exc)}")
        logger.debug(traceback.format_exc())
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "服务器内部错误，请稍后重试",
                },
            },
        )

    logger.info("全局异常处理器已注册")


def _code_to_status(code: str) -> int:
    mapping = {
        "INVALID_REQUEST": 400,
        "NOT_FOUND": 404,
        "RATE_LIMITED": 429,
        "SERVICE_UNAVAILABLE": 503,
        "INTERNAL_ERROR": 500,
    }
    return mapping.get(code, 500)


def _status_to_code(status: int) -> str:
    mapping = {
        400: "INVALID_REQUEST",
        404: "NOT_FOUND",
        429: "RATE_LIMITED",
        500: "INTERNAL_ERROR",
        503: "SERVICE_UNAVAILABLE",
    }
    return mapping.get(status, "INTERNAL_ERROR")
