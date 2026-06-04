"""统一异常处理。

所有业务异常继承自 `LingboException`，并通过 FastAPI 的 exception_handler
映射为标准 JSON 响应。
"""
from __future__ import annotations

from typing import Any

from fastapi import Request, status
from fastapi.responses import ORJSONResponse


class LingboException(Exception):
    """灵播业务异常基类。"""

    code: int = 50000
    http_status: int = status.HTTP_500_INTERNAL_SERVER_ERROR
    message: str = "服务器内部错误"

    def __init__(
        self,
        message: str | None = None,
        *,
        code: int | None = None,
        http_status: int | None = None,
        data: Any = None,
    ) -> None:
        self.message = message or self.message
        if code is not None:
            self.code = code
        if http_status is not None:
            self.http_status = http_status
        self.data = data
        super().__init__(self.message)


class BusinessError(LingboException):
    """业务通用错误。"""

    code = 40000
    http_status = status.HTTP_400_BAD_REQUEST
    message = "业务处理失败"


class ValidationError(LingboException):
    """参数验证失败（区别于 Pydantic 的 422）。"""

    code = 40001
    http_status = status.HTTP_400_BAD_REQUEST
    message = "参数验证失败"


class AuthenticationError(LingboException):
    """认证失败（401）。"""

    code = 40100
    http_status = status.HTTP_401_UNAUTHORIZED
    message = "未登录或登录已过期"


class AuthorizationError(LingboException):
    """权限不足（403）。"""

    code = 40300
    http_status = status.HTTP_403_FORBIDDEN
    message = "权限不足"


class NotFoundError(LingboException):
    """资源不存在（404）。"""

    code = 40400
    http_status = status.HTTP_404_NOT_FOUND
    message = "资源不存在"


class RateLimitError(LingboException):
    """限流（429）。"""

    code = 42900
    http_status = status.HTTP_429_TOO_MANY_REQUESTS
    message = "请求过于频繁，请稍后再试"


class BilibiliAPIError(LingboException):
    """B 站 API 调用失败。"""

    code = 50200
    http_status = status.HTTP_502_BAD_GATEWAY
    message = "B 站 API 调用失败"


class ThirdPartyError(LingboException):
    """第三方服务调用失败。"""

    code = 50300
    http_status = status.HTTP_503_SERVICE_UNAVAILABLE
    message = "第三方服务不可用"


class ConfigurationError(LingboException):
    """配置错误（启动期 fail-fast）。"""

    code = 50010
    http_status = status.HTTP_500_INTERNAL_SERVER_ERROR
    message = "服务配置错误"


async def lingbo_exception_handler(request: Request, exc: LingboException) -> ORJSONResponse:
    """统一异常处理函数。"""
    # 开发环境打印完整堆栈，生产环境只记日志
    from app.core.logging import logger

    if exc.http_status >= 500:
        logger.exception(
            "Server error",
            code=exc.code,
            message=exc.message,
            path=str(request.url.path),
        )
    else:
        logger.warning(
            "Client error",
            code=exc.code,
            message=exc.message,
            path=str(request.url.path),
        )

    return ORJSONResponse(
        status_code=exc.http_status,
        content={
            "code": exc.code,
            "message": exc.message,
            "data": exc.data,
        },
    )
