"""
DeepSeek API LLM 实现

通过 DeepSeek API 调用 deepseek-chat 模型。
支持:
  - 同步生成
  - 流式生成 (SSE)
  - 系统提示词
  - 多轮对话历史
  - Token 用量统计

API 文档: https://platform.deepseek.com/api-docs
"""

from __future__ import annotations

import json
import logging
from typing import AsyncGenerator, List, Optional

import httpx

from core.config import get_settings
from core.exceptions import LLMConfigError, LLMError
from domain.interfaces.llm import LLMProvider
from domain.models.session import Message

logger = logging.getLogger(__name__)


class DeepSeekProvider(LLMProvider):
    """
    DeepSeek API 实现

    通过 HTTP 调用 DeepSeek 官方 API，支持流式输出。
    使用 httpx 实现异步 HTTP 请求。
    """

    def __init__(self):
        self._settings = get_settings()

        # 校验 API Key
        if not self._settings.DEEPSEEK_API_KEY or \
           self._settings.DEEPSEEK_API_KEY == "your_deepseek_api_key_here":
            raise LLMConfigError()

        self._api_key = self._settings.DEEPSEEK_API_KEY
        self._base_url = self._settings.DEEPSEEK_BASE_URL.rstrip("/")
        self._model = self._settings.DEEPSEEK_MODEL
        self._default_max_tokens = self._settings.DEEPSEEK_MAX_TOKENS
        self._default_temperature = self._settings.DEEPSEEK_TEMPERATURE

        # API 端点
        self._chat_url = f"{self._base_url}/v1/chat/completions"

        # HTTP 客户端 (连接池)
        self._client = httpx.AsyncClient(
            timeout=httpx.Timeout(60.0, connect=10.0),
            follow_redirects=True,
        )

        logger.info(
            f"DeepSeek Provider 初始化完成: "
            f"model={self._model}, base_url={self._base_url}"
        )

    def _build_messages(
        self,
        system_prompt: str,
        messages: List[Message],
    ) -> List[dict]:
        """
        构建 DeepSeek API 要求的 messages 格式

        Args:
            system_prompt: 系统提示词
            messages: 对话历史消息列表

        Returns:
            API 格式的消息列表
        """
        api_messages = [{"role": "system", "content": system_prompt}]

        for msg in messages:
            api_messages.append({
                "role": msg.role.value,
                "content": msg.content,
            })

        return api_messages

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
            messages: 对话历史
            max_tokens: 最大生成 token 数
            temperature: 生成温度

        Returns:
            生成的文本内容
        """
        payload = {
            "model": self._model,
            "messages": self._build_messages(system_prompt, messages),
            "max_tokens": max_tokens or self._default_max_tokens,
            "temperature": temperature or self._default_temperature,
            "stream": False,
        }

        try:
            response = await self._client.post(
                self._chat_url,
                headers={
                    "Authorization": f"Bearer {self._api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )
            response.raise_for_status()
            result = response.json()

            content = result["choices"][0]["message"]["content"]
            usage = result.get("usage", {})
            logger.info(
                f"LLM 调用完成: "
                f"prompt_tokens={usage.get('prompt_tokens', 'N/A')}, "
                f"completion_tokens={usage.get('completion_tokens', 'N/A')}"
            )
            return content

        except httpx.HTTPStatusError as e:
            logger.error(f"DeepSeek API HTTP 错误: {e.response.status_code} - {e.response.text}")
            raise LLMError(
                message=f"DeepSeek API 调用失败: HTTP {e.response.status_code}",
                details={"status_code": e.response.status_code},
            )
        except httpx.TimeoutException:
            logger.error("DeepSeek API 请求超时")
            raise LLMError(message="DeepSeek API 请求超时")
        except Exception as e:
            logger.error(f"DeepSeek API 调用异常: {e}")
            raise LLMError(message=f"LLM 调用失败: {e!s}")

    async def generate_stream(
        self,
        system_prompt: str,
        messages: List[Message],
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
    ) -> AsyncGenerator[str, None]:
        """
        流式生成回复 (SSE)

        逐 chunk 从 DeepSeek API 读取流式响应，
        每次 yield 一个文本片段供前端实时渲染。

        Args:
            system_prompt: 系统提示词
            messages: 对话历史
            max_tokens: 最大生成 token 数
            temperature: 生成温度

        Yields:
            文本片段 (可能为空字符串)
        """
        payload = {
            "model": self._model,
            "messages": self._build_messages(system_prompt, messages),
            "max_tokens": max_tokens or self._default_max_tokens,
            "temperature": temperature or self._default_temperature,
            "stream": True,
        }

        try:
            async with self._client.stream(
                "POST",
                self._chat_url,
                headers={
                    "Authorization": f"Bearer {self._api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            ) as response:
                response.raise_for_status()

                # 解析 SSE 流
                async for line in response.aiter_lines():
                    if not line.startswith("data: "):
                        continue

                    data = line[6:].strip()  # 去掉 "data: " 前缀

                    # SSE 结束标记
                    if data == "[DONE]":
                        break

                    try:
                        chunk = json.loads(data)
                        delta = chunk.get("choices", [{}])[0].get("delta", {})
                        content = delta.get("content", "")
                        if content:
                            yield content
                    except json.JSONDecodeError:
                        logger.warning(f"SSE 解析失败: {data[:100]}")
                        continue

        except httpx.HTTPStatusError as e:
            logger.error(f"DeepSeek 流式 API HTTP 错误: {e.response.status_code}")
            raise LLMError(
                message=f"流式生成失败: HTTP {e.response.status_code}",
                details={"status_code": e.response.status_code},
            )
        except httpx.TimeoutException:
            logger.error("DeepSeek 流式 API 请求超时")
            raise LLMError(message="流式生成请求超时")
        except Exception as e:
            logger.error(f"DeepSeek 流式 API 异常: {e}")
            raise LLMError(message=f"流式生成失败: {e!s}")

    @property
    def model_name(self) -> str:
        return self._model

    async def close(self):
        """关闭 HTTP 客户端连接池"""
        await self._client.aclose()
