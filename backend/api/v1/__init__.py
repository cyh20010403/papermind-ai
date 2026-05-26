"""
API v1 版本

所有 v1 路由在此注册。
"""

from fastapi import APIRouter

from .endpoints import papers, chat, sessions, search, embedding

router = APIRouter(prefix="/api/v1")

# 注册子路由
router.include_router(papers.router)
router.include_router(chat.router)
router.include_router(sessions.router)
router.include_router(search.router)
router.include_router(embedding.router)
