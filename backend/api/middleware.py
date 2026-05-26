"""
API 中间件

全局中间件配置:
  - CORS: 允许前端跨域访问
  - 请求日志: 记录所有请求信息
  - 错误处理: 统一异常捕获
  - 请求计时: 记录接口响应时间
"""

from __future__ import annotations

import logging
import time
from typing import Callable

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from core.config import get_settings
from core.exceptions import PaperMindException

logger = logging.getLogger(__name__)


def setup_middlewares(app: FastAPI) -> None:
    """
    配置全局中间件

    Args:
        app: FastAPI 应用实例
    """
    settings = get_settings()

    # ==================== CORS 中间件 ====================

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=[
            "Content-Type",
            "X-Request-ID",
        ],
    )

    # ==================== 请求日志中间件 ====================

    @app.middleware("http")
    async def log_requests(request: Request, call_next: Callable):
        """记录所有 HTTP 请求"""
        start_time = time.time()
        request_id = f"req_{int(start_time * 1000000)}"

        # 在请求状态中记录 request_id
        request.state.request_id = request_id

        # 记录请求开始
        logger.info(
            f"[{request_id}] → {request.method} {request.url.path}"
        )

        try:
            response = await call_next(request)
            elapsed = time.time() - start_time

            # 记录请求完成
            logger.info(
                f"[{request_id}] ← {response.status_code} "
                f"({elapsed:.3f}s)"
            )

            # 添加自定义响应头
            response.headers["X-Request-ID"] = request_id
            return response

        except Exception as exc:
            elapsed = time.time() - start_time
            logger.error(
                f"[{request_id}] ✗ ERROR ({elapsed:.3f}s): {exc!s}",
                exc_info=True,
            )
            raise

    # ==================== 全局异常处理器 ====================

    @app.exception_handler(PaperMindException)
    async def papermind_exception_handler(
        request: Request, exc: PaperMindException
    ):
        """统一处理业务异常"""
        logger.warning(
            f"业务异常: code={exc.code}, message={exc.message}, "
            f"details={exc.details}"
        )
        return JSONResponse(
            status_code=_http_status_from_code(exc.code),
            content=exc.to_dict(),
        )

    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        """处理未预期的全局异常"""
        logger.error(f"未预期异常: {exc!s}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": 9001,
                    "message": "服务器内部错误",
                    "details": {
                        "error": str(exc) if settings.DEBUG else None,
                    },
                }
            },
        )


def _http_status_from_code(code: int) -> int:
    """
    根据业务错误码映射 HTTP 状态码

    规则:
      - 1xxx: 400 Bad Request
      - 2xxx: 404 Not Found (资源的)
      - 3xxx: 500 Internal Server Error
      - 4xxx: 502 Bad Gateway
      - 5xxx: 404 Not Found (会话)
      - 9xxx: 500 Internal Server Error
    """
    if code in (2002, 5001):
        return 404
    if code in (1001, 1002):
        return 400
    if code in (3001, 3002):
        return 404
    if code in (4001, 4002, 4003):
        return 502
    return 500
