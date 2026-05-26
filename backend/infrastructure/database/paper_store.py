"""
论文存储实现 (SQLite)

基于 SQLite 的论文元数据持久化。
Paper 对象本身存在数据库，向量存在 ChromaDB，文件存在本地存储。
"""

from __future__ import annotations

import json
import logging
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple

from core.config import get_settings
from core.constants import PaperStatus
from domain.interfaces.repositories import PaperRepository
from domain.models.paper import Paper

logger = logging.getLogger(__name__)


class SQLitePaperStore(PaperRepository):
    """
    SQLite 论文存储实现

    存储论文元数据 (id, filename, title, authors, status 等)。
    向量数据在 ChromaDB，文件在本地存储。
    """

    def __init__(self):
        self._settings = get_settings()
        db_path = self._settings.DATABASE_URL.replace("sqlite:///", "")
        self._db_path = str(Path(db_path).resolve())
        Path(self._db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
        logger.info(f"SQLite 论文存储初始化完成: {self._db_path}")

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def _init_db(self):
        conn = self._get_connection()
        try:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS papers (
                    id TEXT PRIMARY KEY,
                    filename TEXT NOT NULL,
                    file_path TEXT NOT NULL DEFAULT '',
                    file_size INTEGER NOT NULL DEFAULT 0,
                    title TEXT NOT NULL DEFAULT '',
                    authors TEXT NOT NULL DEFAULT '[]',
                    abstract TEXT NOT NULL DEFAULT '',
                    pages INTEGER NOT NULL DEFAULT 0,
                    chunks_count INTEGER NOT NULL DEFAULT 0,
                    status TEXT NOT NULL DEFAULT 'pending',
                    error_message TEXT,
                    metadata TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_papers_status
                    ON papers(status);

                CREATE INDEX IF NOT EXISTS idx_papers_created
                    ON papers(created_at DESC);
            """)
            conn.commit()
        finally:
            conn.close()

    async def save(self, paper: Paper) -> Paper:
        conn = self._get_connection()
        try:
            paper.updated_at = datetime.now()
            conn.execute(
                """
                INSERT INTO papers (id, filename, file_path, file_size,
                                    title, authors, abstract, pages,
                                    chunks_count, status, error_message,
                                    metadata, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    filename=excluded.filename,
                    file_path=excluded.file_path,
                    file_size=excluded.file_size,
                    title=excluded.title,
                    authors=excluded.authors,
                    abstract=excluded.abstract,
                    pages=excluded.pages,
                    chunks_count=excluded.chunks_count,
                    status=excluded.status,
                    error_message=excluded.error_message,
                    metadata=excluded.metadata,
                    updated_at=excluded.updated_at
                """,
                (
                    paper.id,
                    paper.filename,
                    paper.file_path,
                    paper.file_size,
                    paper.title,
                    json.dumps(paper.authors, ensure_ascii=False),
                    paper.abstract,
                    paper.pages,
                    paper.chunks_count,
                    paper.status.value,
                    paper.error_message,
                    json.dumps(paper.metadata),
                    paper.created_at.isoformat(),
                    paper.updated_at.isoformat(),
                ),
            )
            conn.commit()
            return paper
        finally:
            conn.close()

    async def get(self, paper_id: str) -> Optional[Paper]:
        conn = self._get_connection()
        try:
            row = conn.execute(
                "SELECT * FROM papers WHERE id = ?", (paper_id,)
            ).fetchone()
            if row is None:
                return None
            return self._row_to_paper(row)
        finally:
            conn.close()

    async def delete(self, paper_id: str) -> bool:
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                "DELETE FROM papers WHERE id = ?", (paper_id,)
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    async def list(
        self,
        page: int = 1,
        page_size: int = 20,
        status: Optional[str] = None,
        search: Optional[str] = None,
    ) -> Tuple[List[Paper], int]:
        conn = self._get_connection()
        try:
            conditions = []
            params = []

            if status:
                conditions.append("status = ?")
                params.append(status)

            if search:
                conditions.append("(filename LIKE ? OR title LIKE ?)")
                params.extend([f"%{search}%", f"%{search}%"])

            where = ""
            if conditions:
                where = "WHERE " + " AND ".join(conditions)

            total = conn.execute(
                f"SELECT COUNT(*) FROM papers {where}", params
            ).fetchone()[0]

            offset = (page - 1) * page_size
            rows = conn.execute(
                f"SELECT * FROM papers {where} "
                "ORDER BY created_at DESC LIMIT ? OFFSET ?",
                [*params, page_size, offset],
            ).fetchall()

            papers = [self._row_to_paper(row) for row in rows]
            return papers, total
        finally:
            conn.close()

    async def update_status(
        self,
        paper_id: str,
        status: str,
        error_message: Optional[str] = None,
        pages: int = 0,
        chunks_count: int = 0,
    ) -> bool:
        conn = self._get_connection()
        try:
            conn.execute(
                """
                UPDATE papers SET status = ?, error_message = ?,
                    pages = ?, chunks_count = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    status,
                    error_message,
                    pages,
                    chunks_count,
                    datetime.now().isoformat(),
                    paper_id,
                ),
            )
            conn.commit()
            return True
        finally:
            conn.close()

    def _row_to_paper(self, row: sqlite3.Row) -> Paper:
        return Paper(
            id=row["id"],
            filename=row["filename"],
            file_path=row["file_path"],
            file_size=row["file_size"],
            title=row["title"],
            authors=json.loads(row["authors"]) if row["authors"] else [],
            abstract=row["abstract"],
            pages=row["pages"],
            chunks_count=row["chunks_count"],
            status=PaperStatus(row["status"]),
            error_message=row["error_message"],
            metadata=json.loads(row["metadata"]) if row["metadata"] else {},
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
        )
