"""
PaperMind AI Embedding 编排服务

协调 Embedding 模型 + 向量数据库完成:
  1. 文档向量化 → 存储 (Indexing Pipeline)
  2. 查询向量化 → 检索 (Retrieval Pipeline)

这是一个编排层 (Orchestrator), 不包含具体算法实现,
算法实现在 infrastructure 层。编排层负责:
  - 调用顺序控制
  - 参数传递
  - 异常处理
  - 日志记录
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from core.config import get_settings
from domain.interfaces.embedding import EmbeddingModel
from domain.interfaces.vector_store import VectorStore
from domain.models.paper import PaperChunk

logger = logging.getLogger(__name__)


class EmbeddingService:
    """
    Embedding 编排服务

    职责:
      - Indexing: Chunk → Vector → Store
      - Retrieval: Query → Vector → Search → Ranked Results
      - Management: Delete vectors
    """

    def __init__(
        self,
        embedding_model: EmbeddingModel,
        vector_store: VectorStore,
    ):
        self._embedding = embedding_model
        self._vector_store = vector_store
        self._settings = get_settings()

    # ==================== Indexing Pipeline ====================

    async def embed_and_store(
        self,
        chunks: List[PaperChunk],
        paper_id: str,
    ) -> int:
        """
        文档向量化并存储

        Pipeline:
          chunks → [embed_documents] → vectors → [ChromaDB.add] → done

        Args:
            chunks: 文本 Chunk 列表
            paper_id: 论文 ID (用于命名 Collection)

        Returns:
            成功存储的 Chunk 数量
        """
        if not chunks:
            logger.warning(f"没有 Chunk 需要向量化: paper_id={paper_id}")
            return 0

        texts = [c.content for c in chunks]
        logger.info(
            f"开始向量化存储: paper_id={paper_id}, "
            f"chunks={len(chunks)}, "
            f"model={self._embedding.model_name}"
        )

        # Step 1: 批量向量化
        embeddings = await self._embedding.embed_documents(texts)

        # Step 2: 存入 ChromaDB
        collection_name = f"{self._settings.CHROMA_COLLECTION_PREFIX}{paper_id}"
        stored_count = await self._vector_store.add_chunks(
            chunks=chunks,
            embeddings=embeddings,
            collection_name=collection_name,
        )

        logger.info(
            f"向量化存储完成: paper_id={paper_id}, "
            f"stored={stored_count}/{len(chunks)}"
        )

        return stored_count

    # ==================== Retrieval Pipeline ====================

    async def search(
        self,
        query: str,
        paper_ids: List[str],
        k: Optional[int] = None,
        score_threshold: Optional[float] = None,
    ) -> List[Dict[str, Any]]:
        """
        语义检索

        Pipeline:
          query → [embed_query] → query_vector → [ChromaDB.query] → results

        Args:
            query: 查询文本
            paper_ids: 要检索的论文 ID 列表
            k: 返回 top-k 结果 (默认: settings.RAG_TOP_K = 5)
            score_threshold: 相似度阈值 0~1 (默认: settings.RAG_SCORE_THRESHOLD = 0.75)

        Returns:
            检索结果列表, 按相关度降序排列:
            [{chunk_id, content, score, metadata: {paper_id, page_number, ...}}]

        空结果场景:
          - query 为空 → []
          - paper_ids 为空 → []
          - 所有 collection 都不存在 → []
          - 所有结果分数 < threshold → []
        """
        if not query or not query.strip():
            logger.warning("检索查询为空")
            return []

        if not paper_ids:
            logger.warning("未指定检索的论文 ID")
            return []

        k = k or self._settings.RAG_TOP_K
        score_threshold = score_threshold or self._settings.RAG_SCORE_THRESHOLD

        # Step 1: 查询向量化
        logger.debug(f"查询向量化: query='{query[:50]}...'")
        query_vector = await self._embedding.embed_query(query)

        # Step 2: 构建 collection 名称
        collection_names = [
            f"{self._settings.CHROMA_COLLECTION_PREFIX}{pid}"
            for pid in paper_ids
        ]

        # Step 3: 向量检索 (ChromaDB + 全局 Top-K + MMR)
        results = await self._vector_store.similarity_search(
            query_embedding=query_vector,
            collection_names=collection_names,
            k=k,
            score_threshold=score_threshold,
        )

        logger.info(
            f"检索完成: query='{query[:30]}...', "
            f"papers={len(paper_ids)}, "
            f"results={len(results)}"
        )

        return results

    # ==================== 管理操作 ====================

    async def delete_paper_vectors(self, paper_id: str) -> bool:
        """
        删除论文的所有向量数据

        删除论文时调用, 同时清理 ChromaDB 中的数据。

        Args:
            paper_id: 论文 ID

        Returns:
            True: 删除成功
            False: Collection 不存在
        """
        collection_name = f"{self._settings.CHROMA_COLLECTION_PREFIX}{paper_id}"
        result = await self._vector_store.delete_collection(collection_name)
        if result:
            logger.info(f"论文向量已删除: paper_id={paper_id}")
        return result
