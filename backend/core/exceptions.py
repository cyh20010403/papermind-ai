"""
PaperMind AI 全局异常定义模块

统一异常体系，所有业务异常继承自 PaperMindException。
API 层通过全局异常处理器捕获并转换为标准 HTTP 响应。

异常层级:
  Exception
    └── PaperMindException (基类)
          ├── NotFoundError       (资源不存在)
          ├── ValidationError     (参数校验失败)
          ├── FileOperationError  (文件操作异常)
          ├── LLMError            (LLM 调用异常)
          ├── RAGError            (RAG 检索异常)
          ├── EmbeddingError      (Embedding 异常)
          └── ConfigurationError  (配置错误)
"""

from typing import Any, Dict, Optional


class PaperMindException(Exception):
    """
    应用异常基类

    所有业务异常统一继承此类，确保异常处理一致性。

    Attributes:
        message: 错误描述
        code: 错误码 (参考 constants.ERROR_CODES)
        details: 错误详情 (可选，用于调试)
    """

    def __init__(
        self,
        message: str = "系统内部错误",
        code: int = 9001,
        details: Optional[Dict[str, Any]] = None,
    ):
        self.message = message
        self.code = code
        self.details = details or {}
        super().__init__(self.message)

    def to_dict(self) -> Dict[str, Any]:
        """将异常转换为字典格式，用于 API 响应"""
        return {
            "error": {
                "code": self.code,
                "message": self.message,
                "details": self.details,
            }
        }


# ==================== 资源异常 ====================


class NotFoundError(PaperMindException):
    """资源不存在异常"""

    def __init__(
        self,
        message: str = "请求的资源不存在",
        code: int = 2002,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(message=message, code=code, details=details)


class SessionNotFoundError(NotFoundError):
    """会话不存在"""

    def __init__(self, session_id: str):
        super().__init__(
            message=f"会话 {session_id} 不存在",
            code=5001,
            details={"session_id": session_id},
        )


class PaperNotFoundError(NotFoundError):
    """论文不存在"""

    def __init__(self, paper_id: str):
        super().__init__(
            message=f"论文 {paper_id} 不存在",
            code=2002,
            details={"paper_id": paper_id},
        )


# ==================== 校验异常 ====================


class ValidationError(PaperMindException):
    """参数校验异常"""

    def __init__(
        self,
        message: str = "参数校验失败",
        code: int = 1001,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(message=message, code=code, details=details)


# ==================== 文件操作异常 ====================


class FileOperationError(PaperMindException):
    """文件操作异常"""

    def __init__(
        self,
        message: str = "文件操作失败",
        code: int = 1003,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(message=message, code=code, details=details)


class FileTypeNotAllowedError(FileOperationError):
    """文件类型不支持"""

    def __init__(self, ext: str):
        super().__init__(
            message=f"文件类型 '{ext}' 不被支持",
            code=1001,
            details={"extension": ext},
        )


class FileSizeExceededError(FileOperationError):
    """文件大小超限"""

    def __init__(self, size_mb: float, max_mb: int):
        super().__init__(
            message=f"文件大小 {size_mb:.1f}MB 超过限制 {max_mb}MB",
            code=1002,
            details={"size_mb": size_mb, "max_mb": max_mb},
        )


# ==================== LLM 异常 ====================


class LLMError(PaperMindException):
    """LLM 调用异常"""

    def __init__(
        self,
        message: str = "LLM 调用失败",
        code: int = 4001,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(message=message, code=code, details=details)


class LLMConfigError(LLMError):
    """LLM 配置错误 (如 API Key 未配置)"""

    def __init__(self):
        super().__init__(
            message="DeepSeek API Key 未配置，请在 .env 中设置 DEEPSEEK_API_KEY",
            code=4002,
        )


class LLMTokenLimitError(LLMError):
    """Token 超限异常"""

    def __init__(self, token_count: int, max_tokens: int):
        super().__init__(
            message=f"Token 数量 {token_count} 超过限制 {max_tokens}",
            code=4003,
            details={"token_count": token_count, "max_tokens": max_tokens},
        )


# ==================== RAG 异常 ====================


class RAGError(PaperMindException):
    """RAG 检索异常"""

    def __init__(
        self,
        message: str = "RAG 检索失败",
        code: int = 3001,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(message=message, code=code, details=details)


# ==================== Embedding 异常 ====================


class EmbeddingError(PaperMindException):
    """Embedding 生成异常"""

    def __init__(
        self,
        message: str = "向量化失败",
        code: int = 3001,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(message=message, code=code, details=details)


# ==================== 配置异常 ====================


class ConfigurationError(PaperMindException):
    """配置错误异常"""

    def __init__(
        self,
        message: str = "配置错误",
        code: int = 9001,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(message=message, code=code, details=details)
