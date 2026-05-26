"""
Embedding 状态 API 端点

提供模型加载状态和下载进度的查询接口。
"""

from __future__ import annotations

import logging

from fastapi import APIRouter

from infrastructure.embedding import bge_provider

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/embedding",
    tags=["Embedding"],
)


@router.get("/progress", summary="获取模型下载进度")
async def embedding_progress():
    """
    获取 BGE 模型下载进度

    首次使用时模型需要从 HuggingFace 下载 (约 2.2GB)，
    通过此接口查询实时进度。

    Returns:
        Dict: {status, progress, current_file, downloaded_bytes,
               total_bytes, completed_files, total_files, error}
    """
    progress = bge_provider.get_download_progress()
    progress["model_loaded"] = bge_provider._model_instance is not None
    return progress
