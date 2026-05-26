"""
端口接口包 - 依赖倒置的核心

定义抽象接口 (协议)，具体实现在 infrastructure 层。
领域层只依赖这些接口，不依赖具体实现。
"""
from .repositories import PaperRepository, SessionRepository
from .vector_store import VectorStore
from .embedding import EmbeddingModel
from .llm import LLMProvider

__all__ = [
    "PaperRepository",
    "SessionRepository",
    "VectorStore",
    "EmbeddingModel",
    "LLMProvider",
]
