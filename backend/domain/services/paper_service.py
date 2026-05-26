"""
论文管理服务

处理论文上传、解析、查询、删除等业务逻辑。
协调 DocumentService、EmbeddingService、PaperRepository。
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from core.config import get_settings
from core.constants import PaperStatus
from core.exceptions import PaperNotFoundError
from domain.interfaces.repositories import PaperRepository
from domain.models.paper import Paper
from domain.services.document_service import DocumentService
from domain.services.embedding_service import EmbeddingService
from infrastructure.storage.local_storage import LocalFileStorage

logger = logging.getLogger(__name__)


class PaperService:
    """
    论文管理服务

    处理论文的完整生命周期:
      上传 → 校验 → 持久化 → 解析 → 向量化 → 可检索
    """

    def __init__(
        self,
        paper_repo: PaperRepository,
        document_service: DocumentService,
        embedding_service: EmbeddingService,
        file_storage: LocalFileStorage,
    ):
        self._paper_repo = paper_repo
        self._document_service = document_service
        self._embedding_service = embedding_service
        self._file_storage = file_storage
        self._settings = get_settings()

    async def upload_paper(
        self,
        file_content: bytes,
        filename: str,
    ) -> Paper:
        """
        上传论文

        流程:
          1. 校验文件合法性
          2. 保存文件到本地
          3. 创建 Paper 记录
          4. 开始异步处理 (解析 + 向量化)

        Args:
            file_content: 文件内容
            filename: 原文件名

        Returns:
            创建的 Paper 对象
        """
        # Step 1: 校验文件
        self._file_storage.validate_file(
            filename=filename,
            file_size=len(file_content),
        )

        # Step 2: 创建论文记录
        paper = Paper(filename=filename)
        paper.status = PaperStatus.UPLOADING

        # Step 3: 保存文件
        file_path = await self._file_storage.save(file_content, filename)
        paper.file_path = file_path
        paper.file_size = len(file_content)

        # Step 4: 持久化论文记录
        paper.status = PaperStatus.PENDING
        saved_paper = await self._paper_repo.save(paper)

        logger.info(f"论文上传完成: id={paper.id}, filename={filename}")
        return saved_paper

    async def process_paper(self, paper_id: str) -> Paper:
        """
        处理论文 (异步任务)

        解析 PDF → 切分 Chunk → Embedding → 存储向量

        Args:
            paper_id: 论文 ID

        Returns:
            处理完成的 Paper 对象 (状态变为 ready 或 failed)
        """
        paper = await self._paper_repo.get(paper_id)
        if not paper:
            raise PaperNotFoundError(paper_id)

        try:
            # 更新状态为处理中
            paper.update_status(PaperStatus.PROCESSING)
            await self._paper_repo.update_status(
                paper_id, PaperStatus.PROCESSING.value
            )

            # Step 1: 获取文件完整路径
            full_path = await self._file_storage.get_full_path(paper.file_path)
            if not full_path:
                raise FileNotFoundError(f"文件不存在: {paper.file_path}")

            # Step 2: 解析 PDF 并切分
            doc_result = await self._document_service.process_pdf(
                file_path=full_path,
                paper_id=paper_id,
            )

            chunks = doc_result["chunks"]
            metadata = doc_result["metadata"]

            # 更新论文元数据
            paper.title = metadata.get("title") or paper.filename
            paper.authors = metadata.get("authors", [])
            paper.pages = doc_result["total_pages"]
            paper.chunks_count = doc_result["total_chunks"]

            # Step 3: Embedding + 存储
            if chunks:
                stored_count = await self._embedding_service.embed_and_store(
                    chunks=chunks,
                    paper_id=paper_id,
                )
                paper.chunks_count = stored_count

            # Step 4: 更新为完成状态
            paper.update_status(PaperStatus.READY)
            await self._paper_repo.update_status(
                paper_id,
                PaperStatus.READY.value,
                pages=paper.pages,
                chunks_count=paper.chunks_count,
            )

            logger.info(
                f"论文处理成功: id={paper_id}, "
                f"chunks={paper.chunks_count}, pages={paper.pages}"
            )

        except Exception as e:
            logger.error(f"论文处理失败: {e}", exc_info=True)
            paper.update_status(
                PaperStatus.FAILED,
                error_message=str(e),
            )
            await self._paper_repo.update_status(
                paper_id, PaperStatus.FAILED.value, str(e)
            )

        return paper

    async def get_paper(self, paper_id: str) -> Paper:
        """获取论文详情"""
        paper = await self._paper_repo.get(paper_id)
        if not paper:
            raise PaperNotFoundError(paper_id)
        return paper

    async def list_papers(
        self,
        page: int = 1,
        page_size: int = 20,
        status: Optional[str] = None,
        search: Optional[str] = None,
    ) -> Tuple[List[Paper], int]:
        """分页获取论文列表"""
        return await self._paper_repo.list(
            page=page,
            page_size=page_size,
            status=status,
            search=search,
        )

    async def delete_paper(self, paper_id: str) -> bool:
        """
        删除论文

        同时删除:
          1. 数据库记录
          2. 本地文件
          3. 向量数据库中的向量
        """
        paper = await self._paper_repo.get(paper_id)
        if not paper:
            raise PaperNotFoundError(paper_id)

        # 删除向量
        await self._embedding_service.delete_paper_vectors(paper_id)

        # 删除本地文件
        if paper.file_path:
            await self._file_storage.delete(paper.file_path)

        # 删除数据库记录
        result = await self._paper_repo.delete(paper_id)

        logger.info(f"论文已删除: {paper_id}")
        return result
