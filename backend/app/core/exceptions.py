"""统一异常层级"""


class AppError(Exception):
    """应用基础异常"""
    def __init__(self, message: str, code: str = "INTERNAL_ERROR", details: dict = None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.details = details or {}


class ServiceUnavailableError(AppError):
    """外部服务不可用"""
    def __init__(self, message: str, service: str = "", details: dict = None):
        super().__init__(message, code="SERVICE_UNAVAILABLE", details=details)
        self.service = service


class InvalidRequestError(AppError):
    """请求参数错误"""
    def __init__(self, message: str, details: dict = None):
        super().__init__(message, code="INVALID_REQUEST", details=details)


class ResourceNotFoundError(AppError):
    """资源不存在"""
    def __init__(self, message: str, details: dict = None):
        super().__init__(message, code="NOT_FOUND", details=details)


class RateLimitError(AppError):
    """请求频率限制"""
    def __init__(self, message: str, retry_after: int = 60, details: dict = None):
        super().__init__(message, code="RATE_LIMITED", details=details)
        self.retry_after = retry_after
