"""
会话存储实现 (SQLite)

基于 SQLite 的会话和消息持久化。
使用 aiosqlite 实现异步操作。

设计:
  - sessions 表: 会话元数据
  - messages 表: 消息记录 (含引用来源 JSON)
  - 简单可靠，零依赖
  - 生产环境可替换为 PostgreSQL
"""

from __future__ import annotations

import json
import logging
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple

from core.config import get_settings
from core.exceptions import SessionNotFoundError
from domain.interfaces.repositories import SessionRepository
from domain.models.session import CitationSource, Message, Session, SessionStatus

logger = logging.getLogger(__name__)


class SQLiteSessionStore(SessionRepository):
    """
    SQLite 会话存储实现

    使用 sqlite3 (标准库)实现异步会话持久化。
    开发环境直接使用，生产环境可替换为 PostgreSQL。
    """

    def __init__(self):
        self._settings = get_settings()
        # 从 DATABASE_URL 提取文件路径: sqlite:///./data/papermind.db
        db_path = self._settings.DATABASE_URL.replace("sqlite:///", "")
        self._db_path = str(Path(db_path).resolve())

        # 确保目录存在
        Path(self._db_path).parent.mkdir(parents=True, exist_ok=True)

        # 初始化数据库表
        self._init_db()

        logger.info(f"SQLite 会话存储初始化完成: {self._db_path}")

    def _get_connection(self) -> sqlite3.Connection:
        """获取数据库连接"""
        conn = sqlite3.connect(self._db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")  # 写前日志，提升并发
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def _init_db(self):
        """初始化数据库表结构"""
        conn = self._get_connection()
        try:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL DEFAULT '新对话',
                    paper_ids TEXT NOT NULL DEFAULT '[]',
                    status TEXT NOT NULL DEFAULT 'active',
                    message_count INTEGER NOT NULL DEFAULT 0,
                    token_count INTEGER NOT NULL DEFAULT 0,
                    metadata TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS messages (
                    id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL DEFAULT '',
                    sources TEXT NOT NULL DEFAULT '[]',
                    token_count INTEGER NOT NULL DEFAULT 0,
                    metadata TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_messages_session
                    ON messages(session_id, created_at);

                CREATE INDEX IF NOT EXISTS idx_sessions_updated
                    ON sessions(updated_at DESC);
            """)
            conn.commit()
        finally:
            conn.close()

    async def save(self, session: Session) -> Session:
        """创建或更新会话"""
        conn = self._get_connection()
        try:
            session.updated_at = datetime.now()
            conn.execute(
                """
                INSERT INTO sessions (id, title, paper_ids, status, message_count,
                                      token_count, metadata, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    title=excluded.title,
                    paper_ids=excluded.paper_ids,
                    status=excluded.status,
                    message_count=excluded.message_count,
                    token_count=excluded.token_count,
                    metadata=excluded.metadata,
                    updated_at=excluded.updated_at
                """,
                (
                    session.id,
                    session.title,
                    json.dumps(session.paper_ids),
                    session.status.value,
                    session.message_count,
                    session.token_count,
                    json.dumps(session.metadata),
                    session.created_at.isoformat(),
                    session.updated_at.isoformat(),
                ),
            )
            conn.commit()
            return session
        finally:
            conn.close()

    async def get(self, session_id: str) -> Optional[Session]:
        """获取会话"""
        conn = self._get_connection()
        try:
            row = conn.execute(
                "SELECT * FROM sessions WHERE id = ?", (session_id,)
            ).fetchone()

            if row is None:
                return None

            return self._row_to_session(row)
        finally:
            conn.close()

    async def delete(self, session_id: str) -> bool:
        """删除会话 (级联删除消息)"""
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                "DELETE FROM sessions WHERE id = ?", (session_id,)
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    async def list(
        self, page: int = 1, page_size: int = 20
    ) -> Tuple[List[Session], int]:
        """分页获取会话列表"""
        conn = self._get_connection()
        try:
            # 获取总数
            total = conn.execute(
                "SELECT COUNT(*) FROM sessions WHERE status != 'deleted'"
            ).fetchone()[0]

            # 分页查询
            offset = (page - 1) * page_size
            rows = conn.execute(
                "SELECT * FROM sessions WHERE status != 'deleted' "
                "ORDER BY updated_at DESC LIMIT ? OFFSET ?",
                (page_size, offset),
            ).fetchall()

            sessions = [self._row_to_session(row) for row in rows]
            return sessions, total
        finally:
            conn.close()

    async def add_message(self, message: Message) -> Message:
        """添加消息"""

        # 更新会话的消息计数
        conn = self._get_connection()
        try:
            conn.execute(
                """
                INSERT INTO messages (id, session_id, role, content, sources,
                                      token_count, metadata, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    message.id,
                    message.session_id,
                    message.role.value,
                    message.content,
                    json.dumps(
                        [s.model_dump() for s in message.sources],
                        ensure_ascii=False,
                    ),
                    message.token_count,
                    json.dumps(message.metadata),
                    message.created_at.isoformat(),
                ),
            )

            # 更新会话统计
            conn.execute(
                """
                UPDATE sessions SET
                    message_count = message_count + 1,
                    token_count = token_count + ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    message.token_count,
                    datetime.now().isoformat(),
                    message.session_id,
                ),
            )
            conn.commit()
            return message
        finally:
            conn.close()

    async def get_messages(
        self,
        session_id: str,
        page: int = 1,
        page_size: int = 50,
    ) -> Tuple[List[Message], int]:
        """获取会话消息历史"""
        conn = self._get_connection()
        try:
            total = conn.execute(
                "SELECT COUNT(*) FROM messages WHERE session_id = ?",
                (session_id,),
            ).fetchone()[0]

            offset = (page - 1) * page_size
            rows = conn.execute(
                "SELECT * FROM messages WHERE session_id = ? "
                "ORDER BY created_at ASC LIMIT ? OFFSET ?",
                (session_id, page_size, offset),
            ).fetchall()

            messages = [self._row_to_message(row) for row in rows]
            return messages, total
        finally:
            conn.close()

    async def get_recent_messages(
        self, session_id: str, limit: int = 10
    ) -> List[Message]:
        """获取最近 N 条消息"""
        conn = self._get_connection()
        try:
            rows = conn.execute(
                "SELECT * FROM messages WHERE session_id = ? "
                "ORDER BY created_at DESC LIMIT ?",
                (session_id, limit),
            ).fetchall()

            # 反转为正序
            messages = [self._row_to_message(row) for row in reversed(rows)]
            return messages
        finally:
            conn.close()

    # ==================== 辅助方法 ====================

    def _row_to_session(self, row: sqlite3.Row) -> Session:
        """将数据库行转换为 Session 对象"""
        return Session(
            id=row["id"],
            title=row["title"],
            paper_ids=json.loads(row["paper_ids"]),
            status=SessionStatus(row["status"]),
            message_count=row["message_count"],
            token_count=row["token_count"],
            metadata=json.loads(row["metadata"]),
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
        )

    def _row_to_message(self, row: sqlite3.Row) -> Message:
        """将数据库行转换为 Message 对象"""
        sources_data = json.loads(row["sources"])
        sources = [CitationSource(**s) for s in sources_data]

        return Message(
            id=row["id"],
            session_id=row["session_id"],
            role=row["role"],  # Pydantic 自动转为 Enum
            content=row["content"],
            sources=sources,
            token_count=row["token_count"],
            metadata=json.loads(row["metadata"]),
            created_at=datetime.fromisoformat(row["created_at"]),
        )
