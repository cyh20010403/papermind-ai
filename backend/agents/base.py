"""
Agent 基类 (扩展预留)

Agent 是 LLM 驱动的任务执行单元，可调用工具完成复杂任务。
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class ToolResult:
    """工具执行结果"""
    success: bool
    data: Any = None
    error: Optional[str] = None


@dataclass
class AgentResult:
    """Agent 执行结果"""
    success: bool
    output: str
    tool_calls: List[Dict] = field(default_factory=list)
    tokens_used: int = 0
    error: Optional[str] = None


class BaseTool(ABC):
    """工具基类"""
    name: str = ""
    description: str = ""

    @abstractmethod
    async def execute(self, **kwargs) -> ToolResult:
        ...


class BaseAgent(ABC):
    """Agent 基类"""
    name: str = ""
    description: str = ""
    tools: List[BaseTool] = []

    @abstractmethod
    async def run(self, task: str, context: Optional[Dict] = None) -> AgentResult:
        ...
