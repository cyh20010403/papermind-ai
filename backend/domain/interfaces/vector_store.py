"""
向量存储接口

抽象向量数据库操作，支持:
  - 文档向量的增删改查
  - 相似度检索
  - 集合管理

当前实现: ChromaDB
未来可替换: Pinecone, Weaviate, Milvus, Qdrant
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Tuple

from domain.models.paper import PaperChunk


class VectorStore(ABC):
    """向量存储接口"""

    @abstractmethod
    async def add_chunks(
        self,
        chunks: List[PaperChunk],
        embeddings: List[List[float]],
        collection_name: str,
    ) -> int:
        """
        批量添加 Chunk 向量到指定集合

        Args:
            chunks: Chunk 数据列表
            embeddings: 对应的向量列表
            collection_name: 集合名称 (如 paper_{paper_id})

        Returns:
            添加的 Chunk 数量
        """
        ...

    @abstractmethod
    async def similarity_search(
        self,
        query_embedding: List[float],
        collection_names: List[str],
        k: int = 5,
        score_threshold: float = 0.0,
    ) -> List[Dict[str, Any]]:
        """
        向量相似度检索

        Args:
            query_embedding: 查询向量
            collection_names: 要检索的集合列表
            k: 返回 top-k 结果
            score_threshold: 相似度阈值 (0-1)

        Returns:
            检索结果列表，每项包含 content, score, metadata 等
        """
        ...

    @abstractmethod
    async def delete_collection(self, collection_name: str) -> bool:
        """删除整个集合 (删除论文时调用)"""
        ...

    @abstractmethod
    async def delete_chunks(
        self, chunk_ids: List[str], collection_name: str
    ) -> int:
        """从集合中删除指定 Chunk"""
        ...

    @abstractmethod
    async def collection_exists(self, collection_name: str) -> bool:
        """检查集合是否存在"""
        ...

    @abstractmethod
    async def get_collection_stats(
        self, collection_name: str
    ) -> Dict[str, Any]:
        """获取集合统计信息 (Chunk 数量、维度等)"""
        ...
