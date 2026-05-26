"""
PaperMind AI 后端入口

FastAPI 应用初始化与启动。
使用分层架构: API → Domain → Infrastructure。

启动方式:
  uvicorn main:app --reload
  python main.py
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.openapi.docs import get_swagger_ui_html

from api.middleware import setup_middlewares
from api.v1 import router as v1_router
from core.config import get_settings

# ==================== 日志配置 ====================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s:%(lineno)d | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


# ==================== 应用生命周期 ====================


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    应用生命周期管理

    startup:
      - 加载配置
      - 确保数据目录存在
      - 初始化基础设施

    shutdown:
      - 清理资源
      - 关闭连接
    """
    settings = get_settings()

    # --- 启动阶段 ---
    logger.info(f"{'='*50}")
    logger.info(f"  {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"  Debug Mode: {settings.DEBUG}")
    logger.info(f"  Log Level: {settings.LOG_LEVEL}")
    logger.info(f"{'='*50}")

    # 确保必要目录存在
    from pathlib import Path
    Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
    Path(settings.CHROMA_PERSIST_DIR).mkdir(parents=True, exist_ok=True)
    Path("./data").mkdir(parents=True, exist_ok=True)

    logger.info("应用启动完成")
    yield

    # --- 关闭阶段 ---
    logger.info("应用正在关闭...")


# ==================== 创建应用实例 ====================

app = FastAPI(
    title="PaperMind AI API",
    description="企业级 RAG 论文智能问答系统",
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None,  # 自定义文档 URL
    redoc_url="/docs/redoc",
)

# 配置中间件 (CORS, 日志, 异常处理)
setup_middlewares(app)

# 注册路由
app.include_router(v1_router)


# ==================== 自定义文档 ====================


@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui():
    """自定义 Swagger 文档页面"""
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=f"{get_settings().APP_NAME} - API 文档",
        swagger_favicon_url=None,
    )


# ==================== 健康检查 ====================


@app.get("/api/v1/health", tags=["系统"])
async def health_check():
    """
    系统健康检查

    返回系统状态、版本号、组件状态。
    """
    settings = get_settings()
    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "app_name": settings.APP_NAME,
    }


@app.get("/", include_in_schema=False)
async def root():
    """根路径重定向"""
    return {
        "message": f"Welcome to {get_settings().APP_NAME} API",
        "docs": "/docs",
        "version": get_settings().APP_VERSION,
    }


# ==================== 启动入口 ====================

if __name__ == "__main__":
    settings = get_settings()
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower(),
        timeout_keep_alive=300,      # 长连接 5 分钟 (大 PDF 上传)
    )
