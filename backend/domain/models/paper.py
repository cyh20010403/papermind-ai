"""
论文领域模型

定义论文及其文本块 (Chunk) 的数据结构。
所有模型使用 Pydantic v2 的 BaseModel。
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator

from core.constants import AppConstants, PaperStatus


class Paper(BaseModel):
    """
    论文实体

    代表一篇上传的 PDF 论文及其处理状态。

    Attributes:
        id: 论文唯一标识 (UUID)
        filename: 原始文件名
        file_path: 存储路径
        file_size: 文件大小 (字节)
        title: 论文标题 (解析后提取)
        authors: 作者列表 (解析后提取)
        abstract: 论文摘要 (解析后提取)
        pages: 总页数
        chunks_count: 切分后的 Chunk 数量
        status: 处理状态
        metadata: 扩展元数据 (用于灵活扩展)
        created_at: 创建时间
        updated_at: 更新时间
    """

    id: str = Field(default_factory=lambda: uuid4().hex, description="论文 UUID")
    filename: str = Field(..., description="原始文件名")
    file_path: str = Field("", description="服务器文件路径")
    file_size: int = Field(0, description="文件大小 (字节)", ge=0)

    # 解析后提取的元数据
    title: str = Field("", description="论文标题")
    authors: List[str] = Field(default_factory=list, description="作者列表")
    abstract: str = Field("", description="论文摘要")

    # 处理信息
    pages: int = Field(0, description="总页数", ge=0)
    chunks_count: int = Field(0, description="Chunk 数量", ge=0)
    status: PaperStatus = Field(
        default=PaperStatus.PENDING, description="处理状态"
    )
    error_message: Optional[str] = Field(None, description="失败原因")

    # 扩展
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="扩展元数据"
    )
    created_at: datetime = Field(
        default_factory=datetime.now, description="创建时间"
    )
    updated_at: datetime = Field(
        default_factory=datetime.now, description="更新时间"
    )

    @field_validator("filename")
    @classmethod
    def validate_filename(cls, v: str) -> str:
        """校验文件名不为空"""
        if not v or not v.strip():
            raise ValueError("文件名不能为空")
        return v.strip()

    def update_status(self, status: PaperStatus, error_message: Optional[str] = None) -> None:
        """更新论文处理状态"""
        self.status = status
        if error_message:
            self.error_message = error_message
        self.updated_at = datetime.now()

    def to_dict(self) -> Dict[str, Any]:
        """转为字典 (用于 API 响应)"""
        return self.model_dump()

    class Config:
        """模型配置: 允许赋值修改 (非 frozen)"""
        frozen = False


class PaperChunk(BaseModel):
    """
    论文文本块 (Chunk)

    论文文本经过切分后的最小检索单元。

    Attributes:
        id: Chunk 唯一标识 (UUID)
        paper_id: 所属论文 ID
        content: Chunk 文本内容
        chunk_index: 在论文中的序号
        page_number: 来源页码 (如可提取)
        section_title: 所属章节标题 (如可识别)
        token_count: token 数量 (用于 LLM 上下文管理)
        metadata: 扩展元数据
    """

    id: str = Field(default_factory=lambda: uuid4().hex, description="Chunk UUID")
    paper_id: str = Field(..., description="所属论文 ID")
    content: str = Field(..., description="文本内容")
    chunk_index: int = Field(..., description="Chunk 序号", ge=0)
    page_number: int = Field(0, description="来源页码", ge=0)
    section_title: str = Field("", description="章节标题")
    token_count: int = Field(0, description="Token 数量", ge=0)
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="扩展元数据"
    )

    def to_dict(self) -> Dict[str, Any]:
        """转为字典"""
        return self.model_dump()
