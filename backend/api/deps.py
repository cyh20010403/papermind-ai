"""
FastAPI 依赖注入

集中管理所有依赖，使用 FastAPI Depends 机制注入。
确保每个请求获取独立的服务实例，或复用全局单例。
"""

from __future__ import annotations

from typing import AsyncGenerator

from core.config import get_settings
from core.exceptions import LLMConfigError
from domain.services.chat_service import ChatService
from domain.services.document_service import DocumentService
from domain.services.embedding_service import EmbeddingService
from domain.services.paper_service import PaperService
from domain.services.rag_service import RAGService
from infrastructure.database.paper_store import SQLitePaperStore
from infrastructure.database.session_store import SQLiteSessionStore
from infrastructure.database.vector_store import ChromaVectorStore
from infrastructure.embedding.bge_provider import BGEProvider
from infrastructure.llm.deepseek_provider import DeepSeekProvider
from infrastructure.parser.pdf_parser import PDFParser
from infrastructure.parser.text_splitter import TextSplitter
from infrastructure.storage.local_storage import LocalFileStorage


# ==================== 基础设施单例 ====================

_file_storage = None
_vector_store = None
_session_store = None
_paper_store = None
_embedding_model = None
_llm_provider = None


def get_file_storage() -> LocalFileStorage:
    """获取文件存储实例 (单例)"""
    global _file_storage
    if _file_storage is None:
        _file_storage = LocalFileStorage()
    return _file_storage


def get_vector_store() -> ChromaVectorStore:
    """获取向量存储实例 (单例)"""
    global _vector_store
    if _vector_store is None:
        _vector_store = ChromaVectorStore()
    return _vector_store


def get_session_store() -> SQLiteSessionStore:
    """获取会话存储实例 (单例)"""
    global _session_store
    if _session_store is None:
        _session_store = SQLiteSessionStore()
    return _session_store


def get_paper_store() -> SQLitePaperStore:
    """获取论文存储实例 (单例)"""
    global _paper_store
    if _paper_store is None:
        _paper_store = SQLitePaperStore()
    return _paper_store


def get_embedding_model() -> BGEProvider:
    """获取 Embedding 模型实例 (单例)"""
    global _embedding_model
    if _embedding_model is None:
        _embedding_model = BGEProvider()
    return _embedding_model


def get_llm_provider() -> DeepSeekProvider:
    """获取 LLM 实例 (单例)"""
    global _llm_provider
    if _llm_provider is None:
        _llm_provider = DeepSeekProvider()
    return _llm_provider


# ==================== 服务工厂 (每个请求独立) ====================


async def get_paper_service() -> AsyncGenerator[PaperService, None]:
    """
    获取论文管理服务

    每个请求创建新的服务实例，
    但内部组件 (存储/向量库) 复用全局单例。
    """
    service = PaperService(
        paper_repo=get_paper_store(),
        document_service=DocumentService(
            parser=PDFParser(),
            splitter=TextSplitter(),
        ),
        embedding_service=EmbeddingService(
            embedding_model=get_embedding_model(),
            vector_store=get_vector_store(),
        ),
        file_storage=get_file_storage(),
    )
    yield service


async def get_chat_service() -> AsyncGenerator[ChatService, None]:
    """获取对话服务"""
    llm = get_llm_provider()
    service = ChatService(
        session_repo=get_session_store(),
        rag_service=RAGService(llm_provider=llm),
        embedding_service=EmbeddingService(
            embedding_model=get_embedding_model(),
            vector_store=get_vector_store(),
        ),
    )
    yield service


async def get_rag_service() -> AsyncGenerator[RAGService, None]:
    """获取 RAG 服务"""
    llm = get_llm_provider()
    yield RAGService(llm_provider=llm)


async def get_embedding_service() -> AsyncGenerator[EmbeddingService, None]:
    """获取 Embedding 服务"""
    yield EmbeddingService(
        embedding_model=get_embedding_model(),
        vector_store=get_vector_store(),
    )
