"""
对话 API 端点

处理用户提问、流式输出、消息历史。
核心 RAG 交互入口。
"""

from __future__ import annotations

import json
import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sse_starlette.sse import EventSourceResponse

from api.deps import get_chat_service
from domain.services.chat_service import ChatService

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/sessions",
    tags=["对话"],
)


# ==================== 请求/响应模型 ====================


class ChatRequest(BaseModel):
    """对话请求"""

    question: str = Field(..., description="用户问题", min_length=1)
    paper_ids: Optional[List[str]] = Field(
        None, description="检索范围 (默认使用会话绑定的论文)"
    )


class ChatResponse(BaseModel):
    """对话响应 (非流式)"""

    answer: str = Field(..., description="回答内容")
    sources: List[dict] = Field(
        default_factory=list, description="引用来源"
    )
    message_id: str = Field("", description="消息 ID")


# ==================== 流式对话 ====================


@router.post("/{session_id}/chat", summary="提问 (SSE 流式)")
async def chat_stream(
    session_id: str,
    request: ChatRequest,
    chat_service: ChatService = Depends(get_chat_service),
):
    """
    向会话提问，返回 SSE 流式响应

    事件类型:
      - citations: 引用来源列表
      - chunk: 文本片段
      - done: 完成信号
      - error: 错误信息

    前端使用 EventSource 或 fetch + ReadableStream 消费。

    示例 SSE:
      event: citations
      data: [{"chunk_id": "...", "content": "...", "score": 0.95}]

      event: chunk
      data: {"content": "根据论文的分析，"}

      event: chunk
      data: {"content": "该方法在实验中表现良好。"}

      event: done
      data: {"content": "完整回答...", "sources": [...]}
    """
    async def event_generator():
        try:
            async for event in chat_service.ask_stream(
                session_id=session_id,
                question=request.question,
                paper_ids=request.paper_ids,
            ):
                event_type = event["type"]
                event_data = event["data"]

                if event_type == "citations":
                    yield {
                        "event": "citations",
                        "data": json.dumps(event_data, ensure_ascii=False),
                    }

                elif event_type == "chunk":
                    yield {
                        "event": "chunk",
                        "data": json.dumps(event_data, ensure_ascii=False),
                    }

                elif event_type == "done":
                    yield {
                        "event": "done",
                        "data": json.dumps(event_data, ensure_ascii=False),
                    }
                    break

                elif event_type == "error":
                    yield {
                        "event": "error",
                        "data": json.dumps(event_data, ensure_ascii=False),
                    }
                    break

        except Exception as e:
            logger.error(f"SSE 流异常: {e}")
            yield {
                "event": "error",
                "data": json.dumps({"message": str(e)}, ensure_ascii=False),
            }

    return EventSourceResponse(event_generator())


# ==================== 非流式对话 ====================


@router.post("/{session_id}/ask", response_model=ChatResponse, summary="提问 (非流式)")
async def chat_sync(
    session_id: str,
    request: ChatRequest,
    chat_service: ChatService = Depends(get_chat_service),
):
    """
    非流式提问，一次性返回完整回答

    适用于不需要实时渲染的场景。

    Args:
        session_id: 会话 ID
        request: {question, paper_ids?}
        chat_service: 对话服务 (注入)

    Returns:
        ChatResponse: {answer, sources, message_id}
    """
    result = await chat_service.ask(
        session_id=session_id,
        question=request.question,
        paper_ids=request.paper_ids,
    )
    return ChatResponse(**result)


@router.get("/{session_id}/messages", summary="获取消息历史")
async def get_messages(
    session_id: str,
    page: int = 1,
    page_size: int = 50,
    chat_service: ChatService = Depends(get_chat_service),
):
    """
    分页获取会话消息历史

    Args:
        session_id: 会话 ID
        page: 页码
        page_size: 每页数量

    Returns:
        Dict: {items, total, page, page_size}
    """
    messages, total = await chat_service.get_messages(
        session_id=session_id,
        page=page,
        page_size=page_size,
    )
    return {
        "items": [m.model_dump() for m in messages],
        "total": total,
        "page": page,
        "page_size": page_size,
    }
