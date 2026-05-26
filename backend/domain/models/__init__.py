"""
领域模型包

所有实体模型基于 Pydantic BaseModel，提供:
  - 自动类型校验
  - 序列化/反序列化
  - JSON Schema 生成
"""
from .paper import Paper, PaperChunk
from .session import Session, Message, CitationSource

__all__ = ["Paper", "PaperChunk", "Session", "Message", "CitationSource"]
