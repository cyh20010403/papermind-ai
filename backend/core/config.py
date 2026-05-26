"""
PaperMind AI 全局配置模块

使用 Pydantic Settings 从 .env 文件加载所有配置。
所有配置集中管理，通过单例模式全局访问。

设计思路:
  - 所有配置集中在 Settings 类中，避免散落各处
  - 使用 pydantic-settings 自动解析 .env 文件
  - 提供字段校验和默认值
  - 通过 get_settings() 函数实现懒加载单例
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import List, Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    应用全局配置

    所有配置项从 .env 文件加载，也支持环境变量覆盖。
    优先级: 环境变量 > .env 文件 > 默认值
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ==================== 应用基础配置 ====================
    APP_NAME: str = Field(default="PaperMind AI", description="应用名称")
    APP_VERSION: str = Field(default="1.0.0", description="应用版本号")
    DEBUG: bool = Field(default=False, description="调试模式开关")
    LOG_LEVEL: str = Field(default="INFO", description="日志级别")

    # ==================== 服务端口配置 ====================
    HOST: str = Field(default="0.0.0.0", description="服务监听地址")
    PORT: int = Field(default=8000, description="服务监听端口", ge=1, le=65535)

    # ==================== DeepSeek API 配置 ====================
    DEEPSEEK_API_KEY: str = Field(default="", description="DeepSeek API 密钥")
    DEEPSEEK_BASE_URL: str = Field(
        default="https://api.deepseek.com", description="DeepSeek API 地址"
    )
    DEEPSEEK_MODEL: str = Field(
        default="deepseek-chat", description="DeepSeek 模型名称"
    )
    DEEPSEEK_MAX_TOKENS: int = Field(
        default=4096, description="最大生成 token 数", ge=1, le=128000
    )
    DEEPSEEK_TEMPERATURE: float = Field(
        default=0.7, description="生成温度 (0-2)", ge=0, le=2
    )

    # ==================== Embedding 模型配置 ====================
    EMBEDDING_MODEL_NAME: str = Field(
        default="BAAI/bge-m3", description="Embedding 模型名称"
    )
    EMBEDDING_DEVICE: str = Field(default="cpu", description="模型运行设备 (cpu/cuda)")
    EMBEDDING_NORMALIZE: bool = Field(
        default=True, description="是否对向量进行 L2 归一化"
    )
    EMBEDDING_BATCH_SIZE: int = Field(
        default=32, description="Embedding 批处理大小", ge=1, le=256
    )
    EMBEDDING_MAX_SEQ_LENGTH: int = Field(
        default=8192, description="最大序列长度", ge=64, le=8192
    )
    EMBEDDING_CACHE_DIR: str = Field(
        default="./models",
        description="Embedding 模型本地缓存目录",
    )
    HF_ENDPOINT: str = Field(
        default="https://huggingface.co",
        description="HuggingFace 镜像地址 (国内可换 hf-mirror)",
    )

    # ==================== ChromaDB 配置 ====================
    CHROMA_PERSIST_DIR: str = Field(
        default="./chroma_db", description="ChromaDB 持久化目录"
    )
    CHROMA_COLLECTION_PREFIX: str = Field(
        default="paper_", description="Collection 名称前缀"
    )
    CHROMA_DISTANCE_METHOD: str = Field(
        default="cosine", description="距离计算方法 (cosine/l2/ip)"
    )

    # ==================== 数据库配置 ====================
    DATABASE_URL: str = Field(
        default="sqlite:///./data/papermind.db", description="数据库连接 URL"
    )

    # ==================== RAG 配置 ====================
    RAG_CHUNK_SIZE: int = Field(
        default=512, description="文本切分块大小 (字符数)", ge=64, le=2048
    )
    RAG_CHUNK_OVERLAP: int = Field(
        default=128, description="文本切分块重叠大小", ge=0, le=512
    )
    RAG_TOP_K: int = Field(
        default=5, description="检索返回 top-k 结果数", ge=1, le=50
    )
    RAG_SCORE_THRESHOLD: float = Field(
        default=0.75, description="检索相似度阈值", ge=0, le=1
    )
    RAG_CONTEXT_WINDOW_SIZE: int = Field(
        default=10, description="对话上下文窗口大小 (轮数)", ge=0, le=100
    )

    # ==================== 文件存储配置 ====================
    UPLOAD_DIR: str = Field(default="./data/uploads", description="上传文件存储目录")
    MAX_FILE_SIZE_MB: int = Field(
        default=50, description="上传文件最大大小 (MB)", ge=1, le=500
    )
    ALLOWED_EXTENSIONS: str = Field(
        default=".pdf,.png,.jpg,.jpeg", description="允许上传的文件扩展名"
    )

    # ==================== CORS 配置 ====================
    CORS_ORIGINS: str = Field(
        default='["http://localhost:5173"]',
        description="允许的 CORS 来源 (JSON 数组字符串)",
    )

    # ==================== 会话配置 ====================
    SESSION_MEMORY_WINDOW_SIZE: int = Field(
        default=10, description="会话记忆窗口大小 (轮数)"
    )

    # ==================== 计算属性 ====================

    @property
    def cors_origins_list(self) -> List[str]:
        """将 CORS_ORIGINS JSON 字符串解析为列表"""
        try:
            return json.loads(self.CORS_ORIGINS)
        except (json.JSONDecodeError, TypeError):
            return ["http://localhost:5173"]

    @property
    def allowed_extensions_list(self) -> List[str]:
        """将 ALLOWED_EXTENSIONS 字符串解析为列表"""
        return [ext.strip().lower() for ext in self.ALLOWED_EXTENSIONS.split(",")]

    @property
    def upload_dir_path(self) -> Path:
        """获取上传目录的 Path 对象"""
        return Path(self.UPLOAD_DIR)

    @property
    def chroma_persist_path(self) -> str:
        """获取 ChromaDB 持久化目录的绝对路径"""
        return str(Path(self.CHROMA_PERSIST_DIR).resolve())

    @property
    def max_file_size_bytes(self) -> int:
        """获取最大文件大小的字节数"""
        return self.MAX_FILE_SIZE_MB * 1024 * 1024

    # ==================== 字段校验 ====================

    @field_validator("DEEPSEEK_API_KEY")
    @classmethod
    def validate_deepseek_api_key(cls, v: str) -> str:
        """DeepSeek API Key 基础校验"""
        if v and v != "your_deepseek_api_key_here":
            return v
        # 开发模式下允许空值，生产环境会通过接口返回错误
        return v


# ==================== 全局单例 ====================

_settings_instance: Optional[Settings] = None


def get_settings() -> Settings:
    """
    获取全局 Settings 单例

    使用懒加载模式，首次调用时创建实例，后续复用。
    确保整个应用生命周期内配置对象唯一。

    Returns:
        Settings: 全局配置实例
    """
    global _settings_instance
    if _settings_instance is None:
        _settings_instance = Settings()
    return _settings_instance
