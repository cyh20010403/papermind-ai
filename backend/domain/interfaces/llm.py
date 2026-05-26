"""
LLM 接口

抽象大语言模型调用，支持:
  - 同步/异步调用
  - 流式输出 (SSE)
  - 上下文窗口管理

当前实现: DeepSeek API
未来可替换: OpenAI, Claude, 本地部署模型
"""

from abc import ABC, abstractmethod
from typing import AsyncGenerator, List, Optional

from domain.models.session import Message


class LLMProvider(ABC):
    """LLM 提供者接口"""

    @abstractmethod
    async def generate(
        self,
        system_prompt: str,
        messages: List[Message],
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
    ) -> str:
        """
        非流式生成完整回复

        Args:
            system_prompt: 系统提示词
            messages: 对话历史消息
            max_tokens: 最大生成 token 数
            temperature: 生成温度

        Returns:
            生成的文本
        """
        ...

    @abstractmethod
    async def generate_stream(
        self,
        system_prompt: str,
        messages: List[Message],
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
    ) -> AsyncGenerator[str, None]:
        """
        流式生成回复 (用于 SSE)

        每次 yield 一个文本片段，前端实时渲染。

        Args:
            system_prompt: 系统提示词
            messages: 对话历史消息
            max_tokens: 最大生成 token 数
            temperature: 生成温度

        Yields:
            文本片段
        """
        ...

    @property
    @abstractmethod
    def model_name(self) -> str:
        """返回模型名称"""
        ...
