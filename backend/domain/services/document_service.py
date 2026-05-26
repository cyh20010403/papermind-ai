"""
文档处理服务

编排 PDF 解析和文本切分流程。
输入: PDF 文件路径
输出: PaperChunk 列表 (待向量化)
"""

from __future__ import annotations

import logging
from typing import Dict, List, Optional

from core.config import get_settings
from domain.models.paper import PaperChunk
from infrastructure.parser.pdf_parser import PDFParser
from infrastructure.parser.text_splitter import TextSplitter

logger = logging.getLogger(__name__)


class DocumentService:
    """
    文档处理服务

    协调 PDFParser + TextSplitter 完成从 PDF 到 Chunk 的转换。
    """

    def __init__(
        self,
        parser: Optional[PDFParser] = None,
        splitter: Optional[TextSplitter] = None,
    ):
        self._parser = parser or PDFParser()
        self._splitter = splitter or TextSplitter()

    async def process_pdf(
        self,
        file_path: str,
        paper_id: str,
    ) -> Dict:
        """
        处理 PDF 文件: 解析 → 切分

        Args:
            file_path: PDF 文件路径
            paper_id: 论文 ID

        Returns:
            Dict 包含:
              - chunks: List[PaperChunk]
              - metadata: Dict (标题、作者等)
              - total_pages: int
              - total_chunks: int
        """
        logger.info(f"开始处理 PDF: paper_id={paper_id}, file_path={file_path}")

        # Step 1: 解析 PDF
        parse_result = await self._parser.parse(file_path)
        pages = parse_result["pages"]
        metadata = parse_result["metadata"]
        total_pages = parse_result["total_pages"]

        if not pages:
            logger.warning(f"PDF 内容为空: {file_path}")
            return {
                "chunks": [],
                "metadata": metadata,
                "total_pages": total_pages,
                "total_chunks": 0,
            }

        # Step 2: 文本切分
        chunks = await self._splitter.split_pages(
            pages=pages,
            paper_id=paper_id,
        )

        # Step 3: 从元数据提取论文信息
        title = metadata.get("title", "") or ""
        authors_raw = metadata.get("author", "") or ""
        authors = [
            a.strip()
            for a in authors_raw.replace(";", ",").split(",")
            if a.strip()
        ]

        result = {
            "chunks": chunks,
            "metadata": {
                "title": title,
                "authors": authors,
            },
            "total_pages": total_pages,
            "total_chunks": len(chunks),
        }

        logger.info(
            f"PDF 处理完成: paper_id={paper_id}, "
            f"pages={total_pages}, chunks={len(chunks)}"
        )

        return result
