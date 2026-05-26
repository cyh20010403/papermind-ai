"""
对话管理服务

处理会话和消息的 CRUD 操作。
协调 RAGService、SessionRepository 完成对话。
"""

from __future__ import annotations

import logging
from typing import Any, AsyncGenerator, Dict, List, Optional, Tuple

from core.config import get_settings
from core.exceptions import SessionNotFoundError
from domain.interfaces.repositories import SessionRepository
from domain.models.session import CitationSource, Message, MessageRole, Session
from domain.services.rag_service import RAGService
from domain.services.embedding_service import EmbeddingService

logger = logging.getLogger(__name__)


class ChatService:
    """
    对话管理服务

    处理:
      - 会话创建/查询/删除
      - 消息发送 (含 RAG 检索)
      - 消息历史查询
      - 流式输出
    """

    def __init__(
        self,
        session_repo: SessionRepository,
        rag_service: RAGService,
        embedding_service: EmbeddingService,
    ):
        self._session_repo = session_repo
        self._rag_service = rag_service
        self._embedding_service = embedding_service
        self._settings = get_settings()

    # ==================== 会话管理 ====================

    async def create_session(
        self,
        title: str = "新对话",
        paper_ids: Optional[List[str]] = None,
    ) -> Session:
        """创建新会话"""
        session = Session(
            title=title,
            paper_ids=paper_ids or [],
        )
        return await self._session_repo.save(session)

    async def get_session(self, session_id: str) -> Session:
        """获取会话"""
        session = await self._session_repo.get(session_id)
        if not session:
            raise SessionNotFoundError(session_id)
        return session

    async def list_sessions(
        self, page: int = 1, page_size: int = 20
    ) -> Tuple[List[Session], int]:
        """获取会话列表"""
        return await self._session_repo.list(page=page, page_size=page_size)

    async def delete_session(self, session_id: str) -> bool:
        """删除会话"""
        session = await self._session_repo.get(session_id)
        if not session:
            raise SessionNotFoundError(session_id)
        return await self._session_repo.delete(session_id)

    async def update_session(
        self,
        session_id: str,
        title: Optional[str] = None,
        paper_ids: Optional[List[str]] = None,
    ) -> Session:
        """更新会话"""
        session = await self._session_repo.get(session_id)
        if not session:
            raise SessionNotFoundError(session_id)

        if title is not None:
            session.title = title
        if paper_ids is not None:
            session.paper_ids = paper_ids

        return await self._session_repo.save(session)

    # ==================== 消息管理 ====================

    async def get_messages(
        self,
        session_id: str,
        page: int = 1,
        page_size: int = 50,
    ) -> Tuple[List[Message], int]:
        """获取消息历史"""
        return await self._session_repo.get_messages(
            session_id=session_id,
            page=page,
            page_size=page_size,
        )

    async def get_recent_messages(
        self, session_id: str, limit: int = 10
    ) -> List[Message]:
        """获取最近消息"""
        return await self._session_repo.get_recent_messages(
            session_id=session_id,
            limit=limit,
        )

    # ==================== 对话核心 ====================

    async def ask(
        self,
        session_id: str,
        question: str,
        paper_ids: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        提问 (非流式)

        Args:
            session_id: 会话 ID
            question: 问题
            paper_ids: 检索范围 (默认使用会话绑定的论文)

        Returns:
            Dict: {answer, sources, message_id}
        """
        session = await self.get_session(session_id)
        target_paper_ids = paper_ids or session.paper_ids

        # Step 1: 保存用户消息
        user_message = Message(
            session_id=session_id,
            role=MessageRole.USER,
            content=question,
        )
        await self._session_repo.add_message(user_message)

        # Step 2: RAG 检索
        search_results = await self._embedding_service.search(
            query=question,
            paper_ids=target_paper_ids,
        )

        # Step 3: 获取对话历史 (最近 N 轮)
        chat_history = await self._session_repo.get_recent_messages(
            session_id=session_id,
            limit=self._settings.RAG_CONTEXT_WINDOW_SIZE,
        )

        # Step 4: RAG 生成回答
        answer, sources = await self._rag_service.generate_answer(
            question=question,
            search_results=search_results,
            chat_history=chat_history[:-1],  # 排除刚保存的用户消息
        )

        # Step 5: 保存助手消息
        assistant_message = Message(
            session_id=session_id,
            role=MessageRole.ASSISTANT,
            content=answer,
            sources=sources,
        )
        await self._session_repo.add_message(assistant_message)

        return {
            "answer": answer,
            "sources": [s.model_dump() for s in sources],
            "message_id": assistant_message.id,
        }

    async def ask_stream(
        self,
        session_id: str,
        question: str,
        paper_ids: Optional[List[str]] = None,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        提问 (流式)

        流程:
          1. 保存用户消息
          2. 检索相关 Chunk
          3. 流式生成回答
          4. 完成后保存助手消息

        Yields:
            Dict: {type, data}
              类型: citations | chunk | done | error
        """
        session = await self.get_session(session_id)
        target_paper_ids = paper_ids or session.paper_ids

        # Step 1: 保存用户消息
        user_message = Message(
            session_id=session_id,
            role=MessageRole.USER,
            content=question,
        )
        await self._session_repo.add_message(user_message)

        # Step 2: RAG 检索
        search_results = await self._embedding_service.search(
            query=question,
            paper_ids=target_paper_ids,
        )

        # Step 3: 获取对话历史
        chat_history = await self._session_repo.get_recent_messages(
            session_id=session_id,
            limit=self._settings.RAG_CONTEXT_WINDOW_SIZE,
        )

        # Step 4: 流式生成
        full_content = ""
        final_sources = []

        async for event in self._rag_service.generate_answer_stream(
            question=question,
            search_results=search_results,
            chat_history=chat_history[:-1],
        ):
            if event["type"] == "citations":
                # 发送引用信息
                final_sources = [
                    CitationSource(**s) for s in event["data"]
                ]
                yield event

            elif event["type"] == "chunk":
                full_content += event["data"]
                yield event

            elif event["type"] == "done":
                # 保存助手消息
                assistant_message = Message(
                    session_id=session_id,
                    role=MessageRole.ASSISTANT,
                    content=full_content,
                    sources=final_sources,
                )
                await self._session_repo.add_message(assistant_message)
                yield event

            elif event["type"] == "error":
                yield event
