"""
Embedding 实现包

提供文本向量化能力，基于 sentence-transformers 框架。
"""

from .bge_provider import BGEProvider

__all__ = ["BGEProvider"]
