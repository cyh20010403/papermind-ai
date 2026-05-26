"""
会话与消息领域模型

定义对话会话、消息、引用来源的数据结构。
支持多轮对话和来源引用追溯。
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import uuid4

from pydantic import BaseModel, Field

from core.constants import MessageRole, SessionStatus


class CitationSource(BaseModel):
    """
    引用来源

    标识 LLM 回答中某段内容的原始出处，支持溯源验证。

    Attributes:
        chunk_id: 来源 Chunk ID
        paper_id: 来源论文 ID
        paper_title: 论文标题 (展示用)
        content: 原文片段
        page_number: 来源页码
        score: 检索相似度分数
    """

    chunk_id: str = Field(..., description="来源 Chunk ID")
    paper_id: str = Field(..., description="来源论文 ID")
    paper_title: str = Field("", description="论文标题")
    content: str = Field("", description="原文片段")
    page_number: int = Field(0, description="来源页码")
    score: float = Field(0.0, description="相似度分数", ge=0, le=1)


class Message(BaseModel):
    """
    对话消息

    单条对话消息，可以是用户提问或助手回答。

    Attributes:
        id: 消息唯一标识
        session_id: 所属会话 ID
        role: 消息角色 (user/assistant/system)
        content: 消息内容
        sources: 引用来源列表 (助手回答时填充)
        token_count: token 消耗数
        metadata: 扩展元数据
        created_at: 创建时间
    """

    id: str = Field(default_factory=lambda: uuid4().hex, description="消息 UUID")
    session_id: str = Field(..., description="所属会话 ID")
    role: MessageRole = Field(..., description="消息角色")
    content: str = Field("", description="消息内容")
    sources: List[CitationSource] = Field(
        default_factory=list, description="引用来源"
    )
    token_count: int = Field(0, description="Token 消耗", ge=0)
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="扩展元数据"
    )
    created_at: datetime = Field(
        default_factory=datetime.now, description="创建时间"
    )


class Session(BaseModel):
    """
    对话会话

    一次完整的对话上下文，包含多轮消息和关联论文。

    Attributes:
        id: 会话唯一标识
        title: 会话标题 (由用户命名或自动生成)
        paper_ids: 关联的论文 ID 列表
        status: 会话状态
        message_count: 消息总数
        token_count: 累计 token 消耗
        metadata: 扩展元数据
        created_at: 创建时间
        updated_at: 更新时间
    """

    id: str = Field(default_factory=lambda: uuid4().hex, description="会话 UUID")
    title: str = Field("新对话", description="会话标题")
    paper_ids: List[str] = Field(
        default_factory=list, description="关联论文 ID 列表"
    )
    status: SessionStatus = Field(
        default=SessionStatus.ACTIVE, description="会话状态"
    )
    message_count: int = Field(0, description="消息总数", ge=0)
    token_count: int = Field(0, description="累计 Token 消耗", ge=0)
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="扩展元数据"
    )
    created_at: datetime = Field(
        default_factory=datetime.now, description="创建时间"
    )
    updated_at: datetime = Field(
        default_factory=datetime.now, description="更新时间"
    )
