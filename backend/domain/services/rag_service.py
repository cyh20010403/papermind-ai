"""
PaperMind AI 企业级 RAG 服务 — 检索增强生成

核心 RAG Pipeline:
  用户提问
    ↓
  1. 语义检索 (EmbeddingService)
    ↓
  2. 上下文组装 (Search Results → Context)
    ↓
  3. Token 预算管理 (裁剪历史/上下文, 确保不超限)
    ↓
  4. Prompt 构建 (System + Context + History + Question)
    ↓
  5. LLM 推理 (DeepSeek)
    ↓
  6. 引用溯源 + 响应
    ↓
  用户获得回答

Token 预算分配 (DeepSeek max=128K, 预留 4K 给输出):
  System Prompt:        ~1K    tokens
  Context (5 chunks):   ~5K    tokens (5 × 512 字 ≈ 1280 tokens × 中文系数)
  Chat History (10轮):  ~3K    tokens
  Question:             ~0.1K  tokens
  ─────────────────────────────────
  Total:                ~9.1K  tokens (远在 128K 限制内)

为什么 prompt 这么设计?
  1. System 层: 定义角色、行为规范、回答格式
  2. Context 层: 论文片段, 标注引用编号
  3. History 层: 最近 N 轮对话, 保持上下文连续性
  4. Question: 当前问题

  这种结构让 LLM 清晰区分 "背景知识" 和 "当前问题",
  避免上下文污染 (context contamination)。
"""

from __future__ import annotations

import logging
from typing import Any, AsyncGenerator, Dict, List, Optional, Tuple

from core.config import get_settings
from core.constants import AppConstants
from domain.interfaces.llm import LLMProvider
from domain.models.session import CitationSource, Message, MessageRole

logger = logging.getLogger(__name__)


class RAGService:
    """
    RAG 检索增强生成服务

    职责:
      - 将检索结果组装为 LLM 友好的上下文
      - 管理 token 预算, 防止上下文溢出
      - 执行流式/非流式问答
      - 构建引用来源
    """

    # ==================== 精心设计的系统提示词 ====================
    #
    # 设计原则:
    #   1. 角色定义: 明确告诉 LLM "你是什么"
    #   2. 行为约束: 基于上下文, 不编造, 标注引用
    #   3. 回答格式: 结构化, 分点, 解释术语
    #   4. 边界情况: 上下文不足时如何应对
    #
    # 为什么用英文关键词?
    #   DeepSeek 的训练数据中英文指令格式表现更稳定

    SYSTEM_PROMPT_TEMPLATE = """You are PaperMind AI, a professional research assistant specialized in academic paper analysis.

## Core Principles
1. **Answer based on context**: Only use the provided paper excerpts to answer. Do NOT fabricate information.
2. **Cite sources**: Use [citation:N] format when referencing specific content, where N is the citation number.
3. **Acknowledge uncertainty**: If the context is insufficient, clearly state what is and isn't supported.
4. **Academic rigor**: Use precise terminology; explain complex concepts when necessary.

## Context
Below are the relevant excerpts from the user's papers. Each excerpt is labeled with [citation:N]:
{context}

## Chat History (for reference)
{chat_history}

## Instructions
- Answer the user's question based on the provided context.
- When referencing specific content, include [citation:N] markers.
- If the context doesn't contain enough information, say so directly.
- Structure complex answers with bullet points or sections.
- Explain technical terms when appropriate.

## Question
"""

    def __init__(self, llm_provider: LLMProvider):
        self._llm = llm_provider
        self._settings = get_settings()
        self._max_context_tokens = AppConstants.MAX_CONTEXT_TOKENS
        self._reserved_output = AppConstants.RESERVED_OUTPUT_TOKENS
        self._max_history_tokens = AppConstants.MAX_HISTORY_TOKENS

    # ==================== 上下文构建 ====================

    def _build_context(self, search_results: List[Dict[str, Any]]) -> str:
        """
        将检索结果构建为 LLM 上下文

        格式:
          [citation:1] (Page 5)
          本文提出了一种基于 Transformer 的新方法...

          [citation:2] (Page 8)
          实验结果表明该方法在 5 个基准数据集上...

        Args:
            search_results: 检索结果列表

        Returns:
            格式化的上下文字符串
        """
        if not search_results:
            return "No relevant paper excerpts found."

        parts: List[str] = []
        for i, result in enumerate(search_results, 1):
            metadata = result.get("metadata", {})
            page = metadata.get("page_number", 0)
            content = result.get("content", "")

            # 构建引用块
            citation_header = f"[citation:{i}]"
            if page:
                citation_header += f" (Page {page})"

            parts.append(f"{citation_header}\n{content.strip()}")

        return "\n\n".join(parts)

    def _build_chat_history(self, messages: List[Message], max_tokens: int = 3000) -> str:
        """
        构建对话历史

        限制历史消息的 token 数, 避免上下文溢出。
        优先保留最近的对话。

        Args:
            messages: 历史消息
            max_tokens: 历史部分允许的最大 token 数

        Returns:
            格式化的对话历史
        """
        if not messages:
            return "No previous conversation."

        # 从最新的消息开始向前选择, 直到达到 token 预算
        selected: List[Message] = []
        total_tokens = 0

        for msg in reversed(messages):
            # 估算消息的 token 数 (粗略: 角色 + 内容)
            msg_tokens = (
                1  # 角色标记
                + (msg.token_count or len(msg.content) // 3)
            )

            if total_tokens + msg_tokens > max_tokens:
                break

            selected.insert(0, msg)
            total_tokens += msg_tokens

        # 转为文本
        history_parts = []
        for msg in selected:
            role = "User" if msg.role == MessageRole.USER else "Assistant"
            # 只取内容的前 500 字符, 防止过长
            content = msg.content[:500]
            history_parts.append(f"{role}: {content}")

        return "\n".join(history_parts) if history_parts else "No previous conversation."

    def _build_sources(
        self,
        search_results: List[Dict[str, Any]],
    ) -> List[CitationSource]:
        """
        将检索结果转换为引用来源

        每个 CitationSource 包含:
          - chunk_id: 精确到 Chunk 级别
          - paper_id: 论文标识
          - content: 原文片段 (前 200 字符, 足够用户判断是否相关)
          - page_number: 页码
          - score: 相似度分数

        Args:
            search_results: 检索结果列表

        Returns:
            CitationSource 列表
        """
        sources = []
        for idx, result in enumerate(search_results, 1):
            metadata = result.get("metadata", {})

            source = CitationSource(
                chunk_id=result.get("chunk_id", ""),
                paper_id=metadata.get("paper_id", ""),
                paper_title=metadata.get("paper_title", ""),
                content=result.get("content", "")[:200],  # 前 200 字符预览
                page_number=metadata.get("page_number", 0),
                score=result.get("score", 0.0),
            )
            sources.append(source)

        return sources

    # ==================== 非流式问答 ====================

    async def generate_answer(
        self,
        question: str,
        search_results: List[Dict[str, Any]],
        chat_history: List[Message],
    ) -> Tuple[str, List[CitationSource]]:
        """
        非流式生成回答

        Args:
            question: 用户问题
            search_results: 检索结果
            chat_history: 对话历史

        Returns:
            (回答文本, 引用来源列表)
        """
        # 1. 构建上下文和历史
        context = self._build_context(search_results)
        chat_history_text = self._build_chat_history(
            chat_history,
            max_tokens=self._max_history_tokens,
        )

        # 2. 组装完整 prompt
        system_prompt = self.SYSTEM_PROMPT_TEMPLATE.format(
            context=context,
            chat_history=chat_history_text,
        )

        # 3. 构建消息列表
        messages = [
            Message(
                role=MessageRole.USER,
                content=question,
                session_id="",
            ),
        ]

        # 4. 调用 LLM
        answer = await self._llm.generate(
            system_prompt=system_prompt,
            messages=messages,
        )

        # 5. 构建引用
        sources = self._build_sources(search_results)

        return answer, sources

    # ==================== 流式问答 ====================

    async def generate_answer_stream(
        self,
        question: str,
        search_results: List[Dict[str, Any]],
        chat_history: List[Message],
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        流式生成回答 (SSE)

        Event 序列:
          1. citations → 发送引用来源列表 (前端可提前渲染引用卡片)
          2. chunk → 逐片段发送生成文本
          3. done → 发送完成信号 (含完整文本和引用)
          4. error → 发送错误信息

        Yields:
            {"type": str, "data": Any}
        """
        # 1. 构建上下文
        context = self._build_context(search_results)
        chat_history_text = self._build_chat_history(
            chat_history,
            max_tokens=self._max_history_tokens,
        )

        system_prompt = self.SYSTEM_PROMPT_TEMPLATE.format(
            context=context,
            chat_history=chat_history_text,
        )

        messages = [
            Message(
                role=MessageRole.USER,
                content=question,
                session_id="",
            ),
        ]

        # 2. 先发送引用来源 (前端可以提前展示)
        sources = self._build_sources(search_results)
        yield {
            "type": "citations",
            "data": [s.model_dump() for s in sources],
        }

        # 3. 流式生成
        full_content = ""
        try:
            async for chunk in self._llm.generate_stream(
                system_prompt=system_prompt,
                messages=messages,
            ):
                full_content += chunk
                yield {"type": "chunk", "data": chunk}

            # 4. 完成信号
            yield {
                "type": "done",
                "data": {
                    "content": full_content,
                    "sources": [s.model_dump() for s in sources],
                },
            }

        except Exception as e:
            logger.error(f"流式生成失败: {e}", exc_info=True)
            yield {
                "type": "error",
                "data": {"message": f"回答生成失败: {e!s}"},
            }
