"""
PaperMind AI 常量定义模块

定义全局常量，避免硬编码 magic number/string。
所有常量按照功能域分组管理。
"""

from enum import Enum


# ==================== 论文状态枚举 ====================


class PaperStatus(str, Enum):
    """论文处理状态"""

    UPLOADING = "uploading"  # 上传中
    PENDING = "pending"  # 等待处理
    PROCESSING = "processing"  # 解析中
    READY = "ready"  # 处理完成，可检索
    FAILED = "failed"  # 处理失败
    DELETED = "deleted"  # 已删除


# ==================== 消息角色枚举 ====================


class MessageRole(str, Enum):
    """对话消息角色"""

    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


# ==================== 会话状态枚举 ====================


class SessionStatus(str, Enum):
    """会话状态"""

    ACTIVE = "active"
    ARCHIVED = "archived"
    DELETED = "deleted"


# ==================== Chunk 切分策略枚举 ====================


class SplitterStrategy(str, Enum):
    """文本切分策略"""

    RECURSIVE = "recursive"  # 递归字符切分 (默认)
    MARKDOWN = "markdown"  # Markdown 结构切分
    SEMANTIC = "semantic"  # 语义切分 (基于句号/换行)
    TOKEN = "token"  # 基于 token 数的切分


# ==================== 常量定义 ====================


class AppConstants:
    """应用级常量"""

    # 日期格式
    DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S"
    DATE_FORMAT = "%Y-%m-%d"

    # 分页
    DEFAULT_PAGE_SIZE = 20
    MAX_PAGE_SIZE = 100

    # 上传
    CHUNK_SIZE_READ = 8192  # 文件读取块大小 (字节)

    # 重试
    MAX_RETRIES = 3
    RETRY_BASE_DELAY = 1.0  # 重试基础延迟 (秒)
    RETRY_MAX_DELAY = 60.0  # 重试最大延迟 (秒)

    # Token 限制
    MAX_CONTEXT_TOKENS = 128000  # DeepSeek 最大上下文 token
    RESERVED_OUTPUT_TOKENS = 4096  # 为输出保留的 token 数
    MAX_HISTORY_TOKENS = 32000  # 对话历史最大 token 数


# ==================== HTTP 错误码说明 ====================

# 自定义错误码范围:
#   1001-1010: 文件上传相关
#   2001-2010: 论文处理相关
#   3001-3010: 检索相关
#   4001-4010: LLM 调用相关
#   5001-5010: 会话相关
#   9001-9999: 系统级错误

ERROR_CODES = {
    # 文件上传
    1001: "文件类型不支持",
    1002: "文件大小超限",
    1003: "文件上传失败",
    # 论文处理
    2001: "论文解析失败",
    2002: "论文不存在",
    2003: "论文处理超时",
    # 检索
    3001: "检索失败",
    3002: "无相关结果",
    # LLM
    4001: "LLM 调用失败",
    4002: "API Key 未配置",
    4003: "Token 超限",
    # 会话
    5001: "会话不存在",
    5002: "消息发送失败",
    # 系统
    9001: "内部服务错误",
    9999: "未知错误",
}
