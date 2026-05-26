"""
论文管理 API 端点

处理论文的上传、列表、详情、删除。
"""

from __future__ import annotations

import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Query, UploadFile

from api.deps import get_paper_service
from core.constants import PaperStatus
from domain.models.paper import Paper
from domain.services.paper_service import PaperService

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/papers",
    tags=["论文管理"],
)


@router.post("/upload", response_model=Paper, summary="上传 PDF 论文")
async def upload_paper(
    file: UploadFile = File(..., description="PDF 文件"),
    paper_service: PaperService = Depends(get_paper_service),
):
    """
    上传 PDF 论文

    上传后自动进入异步处理流程:
      上传 → 解析 → 切分 → Embedding → 存储

    Args:
        file: PDF 文件 (multipart/form-data)
        paper_service: 论文服务 (注入)

    Returns:
        Paper: 论文信息 (status 为 pending, 处理完成后变为 ready)
    """
    content = await file.read()
    paper = await paper_service.upload_paper(
        file_content=content,
        filename=file.filename or "unnamed.pdf",
    )

    # 异步启动处理
    # TODO: 替换为 Celery/ARQ 异步任务队列
    import asyncio
    asyncio.create_task(paper_service.process_paper(paper.id))

    return paper


@router.get("", response_model=dict, summary="获取论文列表")
async def list_papers(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    status: Optional[str] = Query(None, description="按状态筛选"),
    search: Optional[str] = Query(None, description="搜索关键词"),
    paper_service: PaperService = Depends(get_paper_service),
):
    """
    分页获取论文列表

    Args:
        page: 页码 (从 1 开始)
        page_size: 每页数量 (最大 100)
        status: 按处理状态筛选
        search: 按文件名/标题搜索

    Returns:
        Dict: {items, total, page, page_size}
    """
    papers, total = await paper_service.list_papers(
        page=page,
        page_size=page_size,
        status=status,
        search=search,
    )
    return {
        "items": [p.model_dump() for p in papers],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/{paper_id}", response_model=Paper, summary="获取论文详情")
async def get_paper(
    paper_id: str,
    paper_service: PaperService = Depends(get_paper_service),
):
    """
    获取单篇论文的详细信息

    Args:
        paper_id: 论文 UUID
        paper_service: 论文服务 (注入)

    Returns:
        Paper: 论文详细信息
    """
    return await paper_service.get_paper(paper_id)


@router.delete("/{paper_id}", summary="删除论文")
async def delete_paper(
    paper_id: str,
    paper_service: PaperService = Depends(get_paper_service),
):
    """
    删除论文

    同时删除:
      - 数据库记录
      - 本地存储的 PDF 文件
      - ChromaDB 中的向量数据

    Args:
        paper_id: 论文 UUID
        paper_service: 论文服务 (注入)

    Returns:
        Dict: {success: true}
    """
    result = await paper_service.delete_paper(paper_id)
    return {"success": result}
