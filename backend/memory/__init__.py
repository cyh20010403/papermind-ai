"""
Memory 子系统 (扩展预留)

后续将实现:
  - BaseMemory: 记忆基类
  - BufferWindowMemory: 滑动窗口记忆
  - SummaryMemory: 摘要压缩记忆
  - VectorMemory: 向量检索记忆

Memory 层次:
  第一层: Buffer Window (当前会话, 最近 N 轮)
  第二层: Summary (长对话压缩摘要)
  第三层: Vector (跨会话语义检索)
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class BaseMemory(ABC):
    """记忆基类"""

    @abstractmethod
    async def add(self, key: str, value: Any) -> None:
        ...

    @abstractmethod
    async def get_context(self, key: str) -> str:
        ...

    @abstractmethod
    async def clear(self, key: str) -> None:
        ...
