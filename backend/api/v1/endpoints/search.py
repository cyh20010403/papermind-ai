"""
语义搜索 API 端点

直接对已索引的论文内容进行语义搜索，不经过 LLM。
用于调试和检索前预览。
"""

from __future__ import annotations

import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, Query

from api.deps import get_embedding_service
from domain.services.embedding_service import EmbeddingService

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/search",
    tags=["搜索"],
)


@router.get("", summary="语义搜索论文内容")
async def search_papers(
    q: str = Query(..., description="搜索查询"),
    paper_ids: str = Query("", description="论文 ID 列表 (逗号分隔)"),
    k: int = Query(5, ge=1, le=20, description="返回 top-k 结果"),
    threshold: float = Query(0.75, ge=0, le=1, description="相似度阈值"),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
):
    """
    语义搜索论文内容

    直接对向量数据库进行语义检索，不经过 LLM。
    返回匹配的文本片段和相似度分数。

    Args:
        q: 搜索查询文本
        paper_ids: 逗号分隔的论文 ID 列表 (空 = 搜索所有)
        k: 返回 top-k 结果
        threshold: 相似度阈值 (0-1)
        embedding_service: Embedding 服务 (注入)

    Returns:
        Dict: {results: [{chunk_id, content, score, metadata}, ...]}
    """
    pid_list = [
        pid.strip() for pid in paper_ids.split(",") if pid.strip()
    ] if paper_ids else []

    results = await embedding_service.search(
        query=q,
        paper_ids=pid_list,
        k=k,
        score_threshold=threshold,
    )

    return {"results": results}
