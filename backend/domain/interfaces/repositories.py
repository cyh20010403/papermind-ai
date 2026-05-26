"""
仓储接口定义

基于 Repository 模式，抽象数据持久化操作。
领域层通过接口访问数据，不关心具体存储实现。
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Tuple

from domain.models.paper import Paper
from domain.models.session import Session, Message


class PaperRepository(ABC):
    """论文仓储接口"""

    @abstractmethod
    async def save(self, paper: Paper) -> Paper:
        """保存论文"""
        ...

    @abstractmethod
    async def get(self, paper_id: str) -> Optional[Paper]:
        """根据 ID 获取论文"""
        ...

    @abstractmethod
    async def delete(self, paper_id: str) -> bool:
        """删除论文"""
        ...

    @abstractmethod
    async def list(
        self,
        page: int = 1,
        page_size: int = 20,
        status: Optional[str] = None,
        search: Optional[str] = None,
    ) -> Tuple[List[Paper], int]:
        """分页获取论文列表，返回 (列表, 总数)"""
        ...

    @abstractmethod
    async def update_status(
        self, paper_id: str, status: str, error_message: Optional[str] = None
    ) -> bool:
        """更新论文处理状态"""
        ...


class SessionRepository(ABC):
    """会话仓储接口"""

    @abstractmethod
    async def save(self, session: Session) -> Session:
        """创建或更新会话"""
        ...

    @abstractmethod
    async def get(self, session_id: str) -> Optional[Session]:
        """根据 ID 获取会话"""
        ...

    @abstractmethod
    async def delete(self, session_id: str) -> bool:
        """删除会话"""
        ...

    @abstractmethod
    async def list(
        self, page: int = 1, page_size: int = 20
    ) -> Tuple[List[Session], int]:
        """分页获取会话列表"""
        ...

    @abstractmethod
    async def add_message(self, message: Message) -> Message:
        """添加消息到会话"""
        ...

    @abstractmethod
    async def get_messages(
        self,
        session_id: str,
        page: int = 1,
        page_size: int = 50,
    ) -> Tuple[List[Message], int]:
        """获取会话消息历史 (分页)"""
        ...

    @abstractmethod
    async def get_recent_messages(
        self, session_id: str, limit: int = 10
    ) -> List[Message]:
        """获取最近 N 条消息"""
        ...
