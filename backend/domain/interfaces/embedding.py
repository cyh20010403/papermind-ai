"""
Embedding 模型接口

抽象文本向量化操作，支持:
  - 文档向量化 (入库)
  - 查询向量化 (检索)
  - 批量向量化
  - 异步执行

当前实现: BAAI/bge-m3
未来可替换: text-embedding-3-small, m3e, etc.
"""

from abc import ABC, abstractmethod
from typing import List


class EmbeddingModel(ABC):
    """Embedding 模型接口"""

    @abstractmethod
    async def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """
        对文档文本进行向量化 (入库用)

        使用 bge-m3 的 passage 模式: "为这个文档生成表示" + text

        Args:
            texts: 文档文本列表

        Returns:
            向量列表，每个向量维度为 1024 (bge-m3)
        """
        ...

    @abstractmethod
    async def embed_query(self, text: str) -> List[float]:
        """
        对查询文本进行向量化 (检索用)

        使用 bge-m3 的 query 模式: "为这个句子生成表示" + text
        query 和 passage 使用不同的指令前缀，提升检索精度。

        Args:
            text: 查询文本

        Returns:
            查询向量，维度 1024
        """
        ...

    @property
    @abstractmethod
    def dimension(self) -> int:
        """返回向量维度"""
        ...

    @property
    @abstractmethod
    def model_name(self) -> str:
        """返回模型名称"""
        ...
