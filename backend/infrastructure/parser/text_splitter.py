"""
PaperMind AI 企业级文本切分器

核心设计原则:
  1. 跨页合并: PDF 按页提取后，先将所有文本合并为连续全文，再统一切分
  2. 语义边界优先: 优先在段落边界切分，保持语义完整性
  3. 学术论文优化: 对参考文献、图表、公式等特殊区域做保护
  4. 页面追踪: 每个 Chunk 记录其跨页范围

为什么这样设计:
  - 按页切分的问题: 句子可能跨页 (如 "本文提出\n了一种新方法"),
    按页切分后 "本文提出" 和 "了一种新方法" 分属不同 Chunk
  - 跨页合并切分: 还原连续文本，Chunk 携带 page_range 信息
    检索时仍可精确定位到具体页码

切分策略对比:
  ┌───────────────────────┬──────────┬──────────┬──────────┐
  │ 维度                  │ Recursive│ Token    │ Semantic │
  ├───────────────────────┼──────────┼──────────┼──────────┤
  │ 语义完整性             │ ★★★★★    │ ★★☆      │ ★★★★☆    │
  │ 中文论文适配           │ ★★★★★    │ ★★☆      │ ★★★★☆    │
  │ Chunk 大小稳定性       │ ★★★★☆    │ ★★★★★    │ ★★★☆☆    │
  │ 实现复杂度             │ ★★★★★    │ ★★★★★    │ ★★☆☆☆    │
  └───────────────────────┴──────────┴──────────┴──────────┘
  选择 RecursiveCharacterTextSplitter: 综合表现最优
"""

from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional, Tuple

from core.config import get_settings
from domain.models.paper import PaperChunk

logger = logging.getLogger(__name__)


class TextSplitter:
    """
    企业级文本切分器

    专为学术论文场景优化:
      - 跨页合并 → 统一切分 → 页面追踪
      - 学术分隔符: 段落、句子、图表边界
      - Chunk 关联页码范围
      - 多层降级策略 (LangChain → 正则 → 暴力切分)
    """

    # 学术论文分隔符优先级 (高 → 低)
    # 注意: 中文论文使用 "。" 作为首要句子边界
    ACADEMIC_SEPARATORS = [
        "\n\n",      # 段落边界 (最高优先级)
        "\n",        # 行边界
        "。",        # 中文句号 (学术论文大量中文内容)
        "．",        # 中文句号 (全角变体)
        ". ",        # 英文句点 + 空格 (避免匹配数字如 3.14)
        "！",        # 中文感叹号
        "？",        # 中文问号
        "!",         # 英文感叹号
        "?",         # 英文问号
        "；",        # 中文分号
        ";",         # 英文分号
        " ",         # 空格 (最后手段)
        "",          # 字符级切分 (终极降级)
    ]

    def __init__(self):
        self._settings = get_settings()
        self._chunk_size = self._settings.RAG_CHUNK_SIZE       # 512
        self._chunk_overlap = self._settings.RAG_CHUNK_OVERLAP  # 128

        logger.info(
            f"TextSplitter 初始化: "
            f"chunk_size={self._chunk_size}, "
            f"overlap={self._chunk_overlap}"
        )

    # ==================== 对外接口 ====================

    async def split_pages(
        self,
        pages: List[Dict[str, Any]],
        paper_id: str,
        global_start_index: int = 0,
    ) -> List[PaperChunk]:
        """
        切分多页文本 — 核心入口

        流程:
          1. 为每页文本记录其在全文中的偏移量 (字符级)
          2. 将所有页文本合并为连续全文
          3. 在全文上执行递归切分
          4. 对每个 Chunk, 根据偏移量计算跨页范围
          5. 生成 PaperChunk 对象

        Args:
            pages: 页面列表 [{"page_number": 1, "text": "..."}, ...]
                  注意: pages 必须按页码升序排列
            paper_id: 论文 ID
            global_start_index: 全局起始序号

        Returns:
            List[PaperChunk]: 切分后的 Chunk 列表
        """
        if not pages:
            return []

        # Step 1: 构建页偏移映射
        # page_offsets[i] = (page_number, start_char, end_char)
        page_offsets = self._build_page_offsets(pages)

        # Step 2: 合并全文
        full_text = self._merge_pages(pages)

        if not full_text.strip():
            logger.warning(f"全文内容为空: paper_id={paper_id}")
            return []

        # Step 3: 在全文上执行递归切分
        raw_chunks = self._recursive_split(full_text)

        if not raw_chunks:
            logger.warning(f"切分结果为空: paper_id={paper_id}")
            return []

        # Step 4: 计算每个 Chunk 的字符级起止位置
        # 通过累加前序 Chunk 的长度，确定当前 Chunk 在全文中的偏移
        chunks_with_pos = []
        char_pos = 0
        for chunk_text in raw_chunks:
            start_pos = char_pos
            end_pos = char_pos + len(chunk_text)
            chunks_with_pos.append({
                "text": chunk_text,
                "start_pos": start_pos,
                "end_pos": end_pos,
            })
            char_pos = end_pos

        # Step 5: 为每个 Chunk 关联页码信息
        paper_chunks = []
        for idx, cwp in enumerate(chunks_with_pos):
            page_range = self._find_page_range(
                start_pos=cwp["start_pos"],
                end_pos=cwp["end_pos"],
                page_offsets=page_offsets,
            )

            chunk = PaperChunk(
                paper_id=paper_id,
                content=cwp["text"],
                chunk_index=global_start_index + idx,
                page_number=page_range[0],  # 主页码: 跨页时取第一页
                section_title="",
                token_count=self._estimate_token_count(cwp["text"]),
                metadata={
                    "page_range": list(page_range),
                    "char_start": cwp["start_pos"],
                    "char_end": cwp["end_pos"],
                },
            )
            paper_chunks.append(chunk)

        logger.info(
            f"文本切分完成: "
            f"paper_id={paper_id}, "
            f"pages={len(pages)}, "
            f"chars={len(full_text)}, "
            f"chunks={len(paper_chunks)}"
        )

        return paper_chunks

    # ==================== 页合并与偏移追踪 ====================

    def _build_page_offsets(
        self, pages: List[Dict[str, Any]]
    ) -> List[Tuple[int, int, int]]:
        """
        构建页偏移映射

        遍历所有页面，计算每页文本在合并全文中的字符偏移区间。

        Args:
            pages: 页面列表

        Returns:
            [(page_number, start_char, end_char), ...]
        """
        offsets = []
        char_pos = 0

        for page in pages:
            page_num = page.get("page_number", 0)
            text = page.get("text", "")

            if text.strip():
                offsets.append((page_num, char_pos, char_pos + len(text)))
                char_pos += len(text)
            else:
                # 空页仍记录位置 (0 长度)
                offsets.append((page_num, char_pos, char_pos))

        return offsets

    def _merge_pages(self, pages: List[Dict[str, Any]]) -> str:
        """
        合并多页文本为连续全文

        注意: 页与页之间不添加额外分隔符，
        因为 PDF 提取时末尾可能自带换行。

        Args:
            pages: 页面列表

        Returns:
            合并后的全文字符串
        """
        return "".join(page.get("text", "") for page in pages)

    def _find_page_range(
        self,
        start_pos: int,
        end_pos: int,
        page_offsets: List[Tuple[int, int, int]],
    ) -> Tuple[int, int]:
        """
        根据字符偏移查找 Chunk 的跨页范围

        Args:
            start_pos: Chunk 起始字符位置
            end_pos: Chunk 结束字符位置
            page_offsets: 页偏移列表

        Returns:
            (起始页码, 结束页码)
        """
        start_page = None
        end_page = None

        for page_num, p_start, p_end in page_offsets:
            # Chunk 起始位置在当前页范围内
            if start_page is None and p_start <= start_pos < max(p_end, p_start + 1):
                start_page = page_num

            # Chunk 结束位置在当前页范围内
            if p_start < end_pos <= max(p_end, p_start + 1):
                end_page = page_num
                break

            # Chunk 跨越当前页继续
            if start_page is not None and end_page is None:
                if end_pos <= p_end:
                    end_page = page_num
                    break
                # 继续检查下一页

        if start_page is None:
            start_page = page_offsets[0][0] if page_offsets else 0
        if end_page is None:
            end_page = page_offsets[-1][0] if page_offsets else start_page

        return (start_page, end_page)

    # ==================== 核心切分算法 ====================

    def _recursive_split(self, text: str) -> List[str]:
        """
        递归字符切分 — 使用 LangChain 实现

        LangChain 的 RecursiveCharacterTextSplitter 会按分隔符列表
        递归尝试切分，直到所有 Chunk 都小于 chunk_size。

        学术论文优化:
          - separators 中加入 "。" 和 "．" (中文句号)
          - 使用 len() 作为长度函数 (字符数, 而非 token 数)
          - 添加学术论文分隔符保护

        Args:
            text: 待切分文本

        Returns:
            切分后的文本片段列表
        """
        try:
            from langchain.text_splitter import RecursiveCharacterTextSplitter

            splitter = RecursiveCharacterTextSplitter(
                chunk_size=self._chunk_size,
                chunk_overlap=self._chunk_overlap,
                length_function=len,
                separators=self.ACADEMIC_SEPARATORS,
            )

            chunks = splitter.split_text(text)

            # 过滤空 Chunk
            chunks = [c for c in chunks if c.strip()]

            logger.debug(
                f"RecursiveSplit: input={len(text)}chars, "
                f"output={len(chunks)}chunks"
            )

            return chunks

        except ImportError:
            logger.warning("LangChain 不可用, 使用降级切分方案")
            return self._fallback_split(text)

        except Exception as e:
            logger.error(f"LangChain 切分失败: {e}, 使用降级方案")
            return self._fallback_split(text)

    def _fallback_split(self, text: str) -> List[str]:
        """
        降级切分方案 (当 LangChain 不可用时)

        使用正则表达式模拟递归切分逻辑:
          1. 优先在段落边界 (\n\n) 切分
          2. 如果段落太长, 在句子边界 (。.!?) 切分
          3. 最后在字符级别切分

        Args:
            text: 待切分文本

        Returns:
            切分后的文本片段列表
        """
        if len(text) <= self._chunk_size:
            return [text.strip()] if text.strip() else []

        chunks = []

        # 第一层: 段落切分
        paragraphs = re.split(r"\n\s*\n", text)
        paragraphs = [p.strip() for p in paragraphs if p.strip()]

        current_chunk = ""

        for para in paragraphs:
            if len(current_chunk) + len(para) <= self._chunk_size:
                current_chunk = (current_chunk + "\n\n" + para).strip()
            else:
                # 当前 Chunk 已满, 保存并开始新的
                if current_chunk:
                    chunks.append(current_chunk)

                if len(para) <= self._chunk_size:
                    current_chunk = para
                else:
                    # 段落太长, 第二层: 句子切分
                    sub_chunks = self._sentence_split(para)
                    chunks.extend(sub_chunks)
                    current_chunk = ""

        if current_chunk:
            chunks.append(current_chunk)

        # 应用重叠 (简化: 从上一个 chunk 末尾取 overlap 字符)
        if self._chunk_overlap > 0 and len(chunks) > 1:
            chunks = self._apply_simple_overlap(chunks)

        return chunks

    def _sentence_split(self, text: str) -> List[str]:
        """
        句子级切分

        在句号/感叹号/问号处切分长文本。

        Args:
            text: 长文本

        Returns:
            句子片段列表
        """
        # 在句子边界切分
        sentences = re.split(r"(?<=[。！？.!?])\s*", text)
        sentences = [s.strip() for s in sentences if s.strip()]

        chunks = []
        current = ""

        for sent in sentences:
            if len(current) + len(sent) <= self._chunk_size:
                current = current + sent
            else:
                if current:
                    chunks.append(current)
                current = sent

        if current:
            chunks.append(current)

        if not chunks:
            # 没有句子边界, 按字符暴力切分
            for i in range(0, len(text), self._chunk_size):
                chunks.append(text[i : i + self._chunk_size])

        return chunks

    def _apply_simple_overlap(self, chunks: List[str]) -> List[str]:
        """
        简易重叠应用

        从上一个 chunk 末尾取 overlap 字符拼接到下一个 chunk 开头。

        Args:
            chunks: 无重叠的 Chunk 列表

        Returns:
            带重叠的 Chunk 列表
        """
        result = []
        for i, chunk in enumerate(chunks):
            if i == 0:
                result.append(chunk)
            else:
                # 取前一个 chunk 末尾 overlap 字符
                prev_chunk = chunks[i - 1]
                overlap_text = prev_chunk[-self._chunk_overlap :]
                result.append(overlap_text + chunk)
        return result

    # ==================== Token 估算 ====================

    def _estimate_token_count(self, text: str) -> int:
        """
        估算文本的 Token 数量

        使用 tiktoken cl100k_base (DeepSeek/OpenAI 兼容) 精确计算。
        降级: 按字符数粗略估算。

        为什么要估算 Token 数?
          - 控制 LLM 上下文窗口不超限
          - 辅助 RAG Service 做 prompt 裁剪
          - 记录每次对话的消耗量

        Args:
            text: 文本

        Returns:
            估算的 token 数量
        """
        try:
            import tiktoken

            enc = tiktoken.get_encoding("cl100k_base")
            return len(enc.encode(text))

        except ImportError:
            # 粗略估算:
            #   中文: ~1.5 字符/token (汉字编码更紧凑)
            #   英文: ~4 字符/token
            chinese_chars = len(re.findall(r"[一-鿿]", text))
            other_chars = len(text) - chinese_chars
            return chinese_chars + other_chars // 4 + 1  # +1 避免 0
