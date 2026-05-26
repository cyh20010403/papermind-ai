"""
会话管理 API 端点

处理会话的 CRUD 操作。
"""

from __future__ import annotations

import logging
from typing import List, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from api.deps import get_chat_service
from domain.models.session import Session
from domain.services.chat_service import ChatService

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/sessions",
    tags=["会话管理"],
)


# ==================== 请求模型 ====================


class CreateSessionRequest(BaseModel):
    """创建会话请求"""

    title: str = Field("新对话", description="会话标题")
    paper_ids: List[str] = Field(
        default_factory=list, description="关联论文 ID"
    )


class UpdateSessionRequest(BaseModel):
    """更新会话请求"""

    title: Optional[str] = Field(None, description="会话标题")
    paper_ids: Optional[List[str]] = Field(
        None, description="关联论文 ID"
    )


# ==================== 端点 ====================


@router.post("", response_model=Session, summary="创建会话")
async def create_session(
    request: CreateSessionRequest,
    chat_service: ChatService = Depends(get_chat_service),
):
    """
    创建新的对话会话

    可选的绑定论文和设置标题。

    Args:
        request: {title?, paper_ids?}
        chat_service: 对话服务 (注入)

    Returns:
        Session: 创建的会话
    """
    return await chat_service.create_session(
        title=request.title,
        paper_ids=request.paper_ids,
    )


@router.get("", summary="获取会话列表")
async def list_sessions(
    page: int = 1,
    page_size: int = 20,
    chat_service: ChatService = Depends(get_chat_service),
):
    """
    分页获取会话列表

    Args:
        page: 页码
        page_size: 每页数量
        chat_service: 对话服务 (注入)

    Returns:
        Dict: {items, total, page, page_size}
    """
    sessions, total = await chat_service.list_sessions(
        page=page,
        page_size=page_size,
    )
    return {
        "items": [s.model_dump() for s in sessions],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/{session_id}", response_model=Session, summary="获取会话详情")
async def get_session(
    session_id: str,
    chat_service: ChatService = Depends(get_chat_service),
):
    """
    获取单次会话的详细信息

    Args:
        session_id: 会话 ID
        chat_service: 对话服务 (注入)

    Returns:
        Session: 会话详细信息
    """
    return await chat_service.get_session(session_id)


@router.patch("/{session_id}", response_model=Session, summary="更新会话")
async def update_session(
    session_id: str,
    request: UpdateSessionRequest,
    chat_service: ChatService = Depends(get_chat_service),
):
    """
    更新会话 (重命名/切换论文)

    Args:
        session_id: 会话 ID
        request: {title?, paper_ids?}
        chat_service: 对话服务 (注入)

    Returns:
        Session: 更新后的会话
    """
    return await chat_service.update_session(
        session_id=session_id,
        title=request.title,
        paper_ids=request.paper_ids,
    )


@router.delete("/{session_id}", summary="删除会话")
async def delete_session(
    session_id: str,
    chat_service: ChatService = Depends(get_chat_service),
):
    """
    删除会话及其所有消息

    Args:
        session_id: 会话 ID
        chat_service: 对话服务 (注入)

    Returns:
        Dict: {success: true}
    """
    result = await chat_service.delete_session(session_id)
    return {"success": result}
