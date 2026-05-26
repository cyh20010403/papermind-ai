"""
PDF 解析器实现

基于 PyMuPDF (fitz) 实现 PDF 文本提取。
支持:
  - 全文文本提取
  - 按页提取
  - 元数据提取 (标题、作者)
  - 目录提取

PyMuPDF 优势:
  - 纯 Python，零系统依赖
  - 处理速度快
  - 文本提取质量高
  - 支持 PDF 加密/解密
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from core.exceptions import FileOperationError

logger = logging.getLogger(__name__)


class PDFParser:
    """
    PDF 文档解析器

    使用 PyMuPDF 解析 PDF 文件，提取文本内容和元数据。
    每页的文本单独提取，保留页码信息用于引用追溯。
    """

    async def parse(self, file_path: str) -> Dict:
        """
        解析 PDF 文件

        Args:
            file_path: PDF 文件路径

        Returns:
            Dict 包含:
              - pages: List[Dict{page_number, text}]
              - metadata: Dict{title, author, subject, ...}
              - total_pages: int
        """
        path = Path(file_path)
        if not path.exists():
            raise FileOperationError(
                message=f"PDF 文件不存在: {file_path}",
                details={"file_path": file_path},
            )

        try:
            import fitz  # PyMuPDF

            doc = fitz.open(file_path)
            total_pages = len(doc)

            logger.info(f"开始解析 PDF: {path.name}, 共 {total_pages} 页")

            # 提取元数据
            metadata = self._extract_metadata(doc)

            # 按页提取文本
            pages = []
            for page_num in range(total_pages):
                page = doc[page_num]
                text = page.get_text()

                if text.strip():
                    pages.append({
                        "page_number": page_num + 1,
                        "text": text.strip(),
                    })

            doc.close()

            result = {
                "total_pages": total_pages,
                "pages": pages,
                "metadata": metadata,
                "filename": path.name,
            }

            logger.info(
                f"PDF 解析完成: {path.name}, "
                f"有效页数: {len(pages)}/{total_pages}, "
                f"总字符数: {sum(len(p['text']) for p in pages)}"
            )

            return result

        except ImportError:
            raise FileOperationError(
                message="PyMuPDF 未安装，请执行: pip install PyMuPDF",
            )
        except Exception as e:
            logger.error(f"PDF 解析失败: {e}")
            raise FileOperationError(
                message=f"PDF 解析失败: {e!s}",
                details={"file_path": file_path},
            )

    async def parse_page(self, file_path: str, page_number: int) -> Optional[str]:
        """
        提取单页文本

        Args:
            file_path: PDF 文件路径
            page_number: 页码 (从 1 开始)

        Returns:
            该页文本，失败返回 None
        """
        try:
            import fitz

            doc = fitz.open(file_path)
            if page_number < 1 or page_number > len(doc):
                return None

            page = doc[page_number - 1]
            text = page.get_text()
            doc.close()
            return text.strip() or None

        except Exception as e:
            logger.error(f"提取第 {page_number} 页文本失败: {e}")
            return None

    async def extract_toc(self, file_path: str) -> List[Dict]:
        """
        提取 PDF 目录

        Args:
            file_path: PDF 文件路径

        Returns:
            目录项列表: [{title, page, level}, ...]
        """
        try:
            import fitz

            doc = fitz.open(file_path)
            toc = doc.get_toc()
            doc.close()

            return [
                {"title": item[1], "page": item[2], "level": item[0]}
                for item in toc
            ]

        except Exception as e:
            logger.warning(f"提取目录失败 (非关键错误): {e}")
            return []

    def _extract_metadata(self, doc) -> Dict[str, str]:
        """提取 PDF 元数据"""
        try:
            meta = doc.metadata or {}
            return {
                "title": meta.get("title", ""),
                "author": meta.get("author", ""),
                "subject": meta.get("subject", ""),
                "keywords": meta.get("keywords", ""),
                "creator": meta.get("creator", ""),
                "producer": meta.get("producer", ""),
            }
        except Exception:
            return {}
