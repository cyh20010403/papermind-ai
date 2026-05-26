"""
PaperMind AI 企业级 Embedding 实现 — BAAI/bge-m3
"""

from __future__ import annotations

import asyncio
import logging
import os
import time
from typing import Dict, List, Optional

from core.config import get_settings
from core.exceptions import EmbeddingError
from domain.interfaces.embedding import EmbeddingModel

logger = logging.getLogger(__name__)

# ==================== 全局单例 ====================

_model_instance = None
_load_time = None
_download_progress = {
    "status": "idle",           # idle | scanning | downloading | completed | error
    "progress": 0.0,            # 0–100
    "current_file": "",
    "downloaded_bytes": 0,
    "total_bytes": 0,
    "completed_files": 0,
    "total_files": 0,
    "error": None,
}


def _local_model_dir() -> str:
    """获取本地模型缓存目录"""
    settings = get_settings()
    model_name = settings.EMBEDDING_MODEL_NAME.split("/")[-1]  # bge-m3
    return os.path.join(settings.EMBEDDING_CACHE_DIR or "./models", model_name)


def _get_model_files() -> List[tuple[str, int]]:
    """
    从 HuggingFace Hub 获取模型文件列表及大小

    返回: [(filename, size_in_bytes), ...]
    """
    from huggingface_hub import HfApi

    settings = get_settings()
    repo_id = settings.EMBEDDING_MODEL_NAME

    api = HfApi()
    all_files = api.list_repo_files(repo_id)

    # 只下载 SentenceTransformer 需要的文件
    skip_prefixes = ("imgs/", "onnx/")
    skip_suffixes = (".jpg", ".png", ".webp", ".DS_Store")
    skip_exact = (".gitattributes", "README.md")

    relevant = [
        f for f in all_files
        if not any(f.startswith(p) for p in skip_prefixes)
        and not any(f.endswith(s) for s in skip_suffixes)
        and f not in skip_exact
    ]

    # 获取文件大小
    file_info = []
    try:
        model_info = api.model_info(repo_id, files_metadata=True)
        for sibling in model_info.siblings:
            if sibling.rfilename in relevant and sibling.size:
                file_info.append((sibling.rfilename, sibling.size))
            elif sibling.rfilename in relevant:
                file_info.append((sibling.rfilename, 0))
    except Exception:
        file_info = [(f, 0) for f in relevant]

    return file_info


def _check_local_model() -> bool:
    """
    检查本地模型是否完整 (所有文件存在)

    Returns:
        True 表示模型已下载完整
    """
    model_dir = _local_model_dir()
    if not os.path.isdir(model_dir):
        return False

    try:
        file_info = _get_model_files()
        if not file_info:
            return False
        for filename, _ in file_info:
            fpath = os.path.join(model_dir, filename)
            if not os.path.isfile(fpath) or os.path.getsize(fpath) == 0:
                return False
        return True
    except Exception:
        return os.path.isdir(model_dir) and len(os.listdir(model_dir)) > 3


def _download_file(url: str, dest: str, timeout: int = 300) -> None:
    """
    下载单个文件，带超时和重试

    Args:
        url: 文件下载 URL
        dest: 目标路径
        timeout: 读取超时秒数 (每次 read() 之间)
    """
    import requests

    os.makedirs(os.path.dirname(dest), exist_ok=True)

    for attempt in range(3):
        try:
            resp = requests.get(
                url,
                stream=True,
                timeout=(15, timeout),     # 连接超时 15s, 读取超时 timeout s
                headers={"User-Agent": "PaperMind-AI/1.0"},
            )
            resp.raise_for_status()

            with open(dest, "wb") as f:
                for chunk in resp.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
            return  # 下载成功

        except requests.RequestException as e:
            logger.warning(
                f"下载失败 (重试 {attempt + 1}/3): {os.path.basename(dest)} — {e}"
            )
            if attempt == 2:
                raise
            time.sleep(2)


def _download_model_files():
    """
    预下载 BGE 模型文件到本地目录

    使用 requests 直连下载，带超时和进度跟踪。
    下载到 {EMBEDDING_CACHE_DIR}/bge-m3/ 目录，
    然后由 SentenceTransformer 从本地加载。
    """
    global _download_progress

    settings = get_settings()
    repo_id = settings.EMBEDDING_MODEL_NAME
    endpoint = (settings.HF_ENDPOINT or "https://huggingface.co").rstrip("/")
    model_dir = _local_model_dir()

    _download_progress["status"] = "scanning"
    logger.info(f"模型本地目录: {model_dir}")

    # 检查是否已下载完整
    if _check_local_model():
        _download_progress["status"] = "completed"
        _download_progress["progress"] = 100.0
        logger.info("模型已存在本地，跳过下载")
        return

    try:
        file_info = _get_model_files()
        if not file_info:
            raise RuntimeError(f"无法获取模型文件列表: {repo_id}")

        total_files = len(file_info)
        total_bytes = sum(sz for _, sz in file_info)
        downloaded_bytes = 0

        _download_progress.update(
            status="downloading",
            total_files=total_files,
            total_bytes=total_bytes,
            completed_files=0,
            downloaded_bytes=0,
            current_file="",
            progress=0.0,
        )

        for idx, (filename, size) in enumerate(file_info):
            dest = os.path.join(model_dir, filename)
            os.makedirs(os.path.dirname(dest), exist_ok=True)

            # 跳过已存在的文件
            if os.path.isfile(dest) and os.path.getsize(dest) > 0:
                logger.info(
                    f"文件已存在, 跳过 [{idx + 1}/{total_files}]: {filename}"
                )
                downloaded_bytes += size if size > 0 else os.path.getsize(dest)
                _download_progress["downloaded_bytes"] = downloaded_bytes
                _download_progress["completed_files"] = idx + 1
                continue

            _download_progress["current_file"] = filename
            _download_progress["progress"] = (
                (downloaded_bytes / total_bytes * 100) if total_bytes > 0
                else (idx / total_files * 100)
            )
            logger.info(
                f"下载 [{idx + 1}/{total_files}]: "
                f"{filename} ({_format_size(size)})"
            )

            url = f"{endpoint}/{repo_id}/resolve/main/{filename}"
            _download_file(url, dest)

            downloaded_bytes += size if size > 0 else os.path.getsize(dest)
            _download_progress["downloaded_bytes"] = downloaded_bytes
            _download_progress["completed_files"] = idx + 1

        _download_progress.update(
            status="completed",
            progress=100.0,
            downloaded_bytes=downloaded_bytes,
            current_file="",
        )
        logger.info(f"模型下载完成: {_format_size(downloaded_bytes)} → {model_dir}")

    except Exception as e:
        _download_progress["status"] = "error"
        _download_progress["error"] = str(e)
        logger.error(f"模型下载失败: {e}")
        raise


def _format_size(bytes_val: int) -> str:
    """格式化文件大小"""
    if bytes_val >= 1_000_000_000:
        return f"{bytes_val / 1_000_000_000:.1f}GB"
    if bytes_val >= 1_000_000:
        return f"{bytes_val / 1_000_000:.1f}MB"
    if bytes_val >= 1_000:
        return f"{bytes_val / 1_000:.1f}KB"
    return f"{bytes_val}B"


def get_bge_model():
    """
    获取 bge-m3 模型单例

    首次加载先预下载模型文件 (带进度跟踪)，再加载到内存。
    """
    global _model_instance, _load_time

    if _model_instance is None:
        settings = get_settings()
        logger.info(
            f"正在加载 Embedding 模型: "
            f"name={settings.EMBEDDING_MODEL_NAME}, "
            f"device={settings.EMBEDDING_DEVICE}"
        )

        # Step 1: 预下载模型文件
        _download_model_files()

        # Step 2: 加载模型到内存
        start = time.time()
        try:
            from sentence_transformers import SentenceTransformer

            _model_instance = SentenceTransformer(
                model_name_or_path=settings.EMBEDDING_MODEL_NAME,
                device=settings.EMBEDDING_DEVICE,
                trust_remote_code=True,
            )
            _model_instance.max_seq_length = settings.EMBEDDING_MAX_SEQ_LENGTH

            # 兼容不同 sentence-transformers 版本
            get_dim = getattr(
                _model_instance, "get_embedding_dimension",
                _model_instance.get_sentence_embedding_dimension,
            )
            dim = get_dim()
            _load_time = time.time() - start
            logger.info(
                f"模型加载成功: "
                f"dim={dim}, "
                f"device={settings.EMBEDDING_DEVICE}, "
                f"load_time={_load_time:.1f}s"
            )
        except ImportError as e:
            raise EmbeddingError(
                message="sentence-transformers 未安装",
                details={"error": str(e)},
            )
        except OSError as e:
            raise EmbeddingError(
                message=f"模型下载失败: {settings.EMBEDDING_MODEL_NAME}",
                details={"error": str(e)},
            )
        except Exception as e:
            raise EmbeddingError(
                message=f"模型加载失败: {e!s}",
                details={"model": settings.EMBEDDING_MODEL_NAME},
            )

    return _model_instance


def get_download_progress() -> Dict:
    """
    获取当前模型下载进度

    用于 API 端点查询下载状态。
    """
    return dict(_download_progress)


class EmbeddingCache:
    """Embedding 结果缓存 (LRU)"""

    def __init__(self, max_size: int = 5000):
        self._cache: Dict[str, List[float]] = {}
        self._max_size = max_size

    def get(self, text: str) -> Optional[List[float]]:
        return self._cache.get(text)

    def set(self, text: str, embedding: List[float]):
        if len(self._cache) >= self._max_size:
            self._cache.pop(next(iter(self._cache)))
        self._cache[text] = embedding

    def clear(self):
        self._cache.clear()


class BGEProvider(EmbeddingModel):
    """
    BAAI/bge-m3 Embedding 实现

    模型加载延迟到第一次向量化调用时执行 (Lazy Loading)。
    上传论文时不会阻塞等待模型加载。
    """

    QUERY_INSTRUCTION = "Represent this sentence for searching relevant passages: "

    def __init__(self):
        """
        初始化 BGE Provider

        注意: 不在 __init__ 中加载模型。
        模型在第一次 embed_documents() 或 embed_query() 时懒加载。
        """
        self._settings = get_settings()
        self._model = None  # 延迟加载
        self._dimension = None
        self._batch_size = self._settings.EMBEDDING_BATCH_SIZE
        self._document_cache = EmbeddingCache(max_size=5000)
        self._load_lock = asyncio.Lock()

        logger.debug("BGE Provider 初始化 (模型未加载, 延迟加载)")

    def _ensure_model(self):
        """
        确保模型已加载 (同步方式)

        注意: 仅在非异步上下文或明确允许阻塞时使用。
        """
        if self._model is None:
            logger.info("触发 Embedding 模型懒加载 (同步)...")
            self._model = get_bge_model()
            self._dimension = self._model.get_embedding_dimension()
            logger.info(f"BGE Provider 就绪: dim={self._dimension}")

    async def _ensure_model_async(self):
        """
        确保模型已加载 (异步方式)

        在线程池中执行模型加载，避免阻塞事件循环。
        持有锁直至加载完成，防止竞态条件。
        """
        if self._model is not None:
            return

        async with self._load_lock:
            if self._model is not None:
                return
            logger.info("触发 Embedding 模型懒加载 (异步)...")
            loop = asyncio.get_running_loop()
            model = await loop.run_in_executor(None, get_bge_model)
            self._model = model
            self._dimension = self._model.get_embedding_dimension()
            logger.info(f"BGE Provider 就绪 (异步): dim={self._dimension}")

    async def embed_documents(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []

        # 懒加载模型 (异步，不阻塞事件循环)
        await self._ensure_model_async()

        uncached_texts, uncached_indices = [], []
        results: List[Optional[List[float]]] = [None] * len(texts)

        for i, text in enumerate(texts):
            cached = self._document_cache.get(text)
            if cached is not None:
                results[i] = cached
            else:
                uncached_texts.append(text)
                uncached_indices.append(i)

        if uncached_texts:
            try:
                embeddings = self._model.encode(
                    uncached_texts,
                    batch_size=self._batch_size,
                    normalize_embeddings=self._settings.EMBEDDING_NORMALIZE,
                    show_progress_bar=False,
                )
                for idx, emb in zip(uncached_indices, embeddings):
                    results[idx] = emb.tolist()
                    self._document_cache.set(texts[idx], emb.tolist())
            except Exception as e:
                raise EmbeddingError(
                    message=f"文档向量化失败: {e!s}",
                    details={"count": len(uncached_texts)},
                )

        valid = [r for r in results if r is not None]
        if len(valid) != len(texts):
            raise EmbeddingError(message=f"部分向量化结果为空: {len(valid)}/{len(texts)}")
        return valid  # type: ignore

    async def embed_query(self, text: str) -> List[float]:
        if not text or not text.strip():
            raise EmbeddingError(message="查询文本不能为空")

        # 懒加载模型 (异步，不阻塞事件循环)
        await self._ensure_model_async()

        try:
            query_text = f"{self.QUERY_INSTRUCTION}{text}"
            embedding = self._model.encode(
                query_text,
                normalize_embeddings=self._settings.EMBEDDING_NORMALIZE,
                show_progress_bar=False,
            )
            return embedding.tolist()
        except Exception as e:
            raise EmbeddingError(message=f"查询向量化失败: {e!s}")

    @property
    def dimension(self) -> int:
        if self._model is None:
            self._ensure_model()
        return self._dimension

    @property
    def model_name(self) -> str:
        return self._settings.EMBEDDING_MODEL_NAME
