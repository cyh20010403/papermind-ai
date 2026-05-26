"""
本地文件存储实现

管理上传文件在本地磁盘的读写。
支持:
  - 文件保存
  - 文件读取
  - 文件删除
  - 文件类型/大小校验

生产环境下可扩展为 S3/MinIO 实现。
"""

from __future__ import annotations

import logging
import os
import uuid
from pathlib import Path
from typing import BinaryIO, Optional

from core.config import get_settings
from core.exceptions import (
    FileOperationError,
    FileSizeExceededError,
    FileTypeNotAllowedError,
)

logger = logging.getLogger(__name__)


class LocalFileStorage:
    """
    本地文件存储

    上传文件保存在配置的 UPLOAD_DIR 目录下。
    文件名使用 UUID 重命名避免冲突。
    """

    def __init__(self):
        self._settings = get_settings()
        self._upload_dir = self._settings.upload_dir_path

        # 确保上传目录存在
        self._upload_dir.mkdir(parents=True, exist_ok=True)

        logger.info(f"本地文件存储初始化完成: {self._upload_dir}")

    def validate_file(self, filename: str, file_size: int) -> None:
        """
        校验文件合法性

        Args:
            filename: 文件名
            file_size: 文件大小 (字节)

        Raises:
            FileTypeNotAllowedError: 文件类型不支持
            FileSizeExceededError: 文件大小超限
        """
        # 校验扩展名
        ext = Path(filename).suffix.lower()
        if ext not in self._settings.allowed_extensions_list:
            raise FileTypeNotAllowedError(ext)

        # 校验文件大小
        if file_size > self._settings.max_file_size_bytes:
            size_mb = file_size / (1024 * 1024)
            raise FileSizeExceededError(size_mb, self._settings.MAX_FILE_SIZE_MB)

    async def save(
        self,
        file_content: bytes,
        original_filename: str,
    ) -> str:
        """
        保存文件到本地存储

        Args:
            file_content: 文件二进制内容
            original_filename: 原始文件名

        Returns:
            保存后的文件路径 (相对于上传目录)
        """
        # 生成唯一文件名，保留扩展名
        ext = Path(original_filename).suffix
        unique_name = f"{uuid.uuid4().hex}{ext}"

        # 按日期划分子目录，避免单目录文件过多
        date_dir = self._get_date_subdir()
        target_dir = self._upload_dir / date_dir
        target_dir.mkdir(parents=True, exist_ok=True)

        target_path = target_dir / unique_name

        try:
            with open(target_path, "wb") as f:
                f.write(file_content)

            # 返回相对路径
            relative_path = str(Path(date_dir) / unique_name)
            logger.info(f"文件保存成功: {original_filename} -> {relative_path}")
            return relative_path

        except IOError as e:
            logger.error(f"文件保存失败: {e}")
            raise FileOperationError(
                message=f"文件保存失败: {e!s}",
                details={"filename": original_filename},
            )

    async def read(self, file_path: str) -> Optional[bytes]:
        """
        读取文件内容

        Args:
            file_path: 相对路径

        Returns:
            文件二进制内容，不存在返回 None
        """
        full_path = self._upload_dir / file_path
        if not full_path.exists():
            logger.warning(f"文件不存在: {file_path}")
            return None

        try:
            with open(full_path, "rb") as f:
                return f.read()
        except IOError as e:
            logger.error(f"文件读取失败: {e}")
            raise FileOperationError(
                message=f"文件读取失败: {e!s}",
                details={"file_path": file_path},
            )

    async def delete(self, file_path: str) -> bool:
        """
        删除文件

        Args:
            file_path: 相对路径

        Returns:
            是否成功删除
        """
        full_path = self._upload_dir / file_path
        if not full_path.exists():
            return False

        try:
            os.remove(full_path)
            logger.info(f"文件已删除: {file_path}")
            return True
        except IOError as e:
            logger.error(f"文件删除失败: {e}")
            return False

    async def get_full_path(self, file_path: str) -> Optional[str]:
        """
        获取文件的完整路径

        Args:
            file_path: 相对路径

        Returns:
            完整路径，文件不存在返回 None
        """
        full_path = self._upload_dir / file_path
        return str(full_path) if full_path.exists() else None

    def _get_date_subdir(self) -> str:
        """获取日期子目录名 (YYYY/MM/DD)"""
        from datetime import datetime
        return datetime.now().strftime("%Y/%m/%d")
