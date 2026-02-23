"""SQLite 기반 LLM 호출 이력 관리."""

from __future__ import annotations

import hashlib
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from vibe_promptgen.config import CONFIG_DIR

DEFAULT_DB_PATH = CONFIG_DIR / "history.sqlite3"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS llm_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    provider TEXT NOT NULL,
    model TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    prompt_hash TEXT NOT NULL,
    output_path TEXT,
    input_tokens INTEGER,
    output_tokens INTEGER,
    total_tokens INTEGER,
    prompt_text TEXT,
    output_text TEXT
);
"""


class HistoryDB:
    """로컬 SQLite 이력 DB."""

    def __init__(self, db_path: str | Path | None = None):
        self.db_path = Path(db_path) if db_path else DEFAULT_DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn: sqlite3.Connection | None = None

    def _get_conn(self) -> sqlite3.Connection:
        if self._conn is None:
            self._conn = sqlite3.connect(str(self.db_path))
            self._conn.execute(_SCHEMA)
            self._conn.commit()
        return self._conn

    def record(
        self,
        *,
        provider: str,
        model: str,
        prompt_text: str,
        output_path: str | None = None,
        input_tokens: int | None = None,
        output_tokens: int | None = None,
        store_prompt: bool = False,
        store_output: bool = False,
        output_text: str | None = None,
    ) -> int:
        """호출 기록을 저장한다. 행 ID를 반환."""
        conn = self._get_conn()
        prompt_hash = hashlib.sha256(prompt_text.encode()).hexdigest()[:16]
        total = None
        if input_tokens is not None and output_tokens is not None:
            total = input_tokens + output_tokens

        cursor = conn.execute(
            """
            INSERT INTO llm_history
                (provider, model, timestamp, prompt_hash, output_path,
                 input_tokens, output_tokens, total_tokens,
                 prompt_text, output_text)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                provider,
                model,
                datetime.now(timezone.utc).isoformat(),
                prompt_hash,
                output_path,
                input_tokens,
                output_tokens,
                total,
                prompt_text if store_prompt else None,
                output_text if store_output else None,
            ),
        )
        conn.commit()
        return cursor.lastrowid  # type: ignore[return-value]

    def list_recent(self, limit: int = 10) -> list[dict[str, Any]]:
        """최근 기록을 조회한다."""
        conn = self._get_conn()
        cursor = conn.execute(
            """
            SELECT id, provider, model, timestamp, prompt_hash,
                   output_path, input_tokens, output_tokens, total_tokens
            FROM llm_history
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        )
        columns = [desc[0] for desc in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def close(self) -> None:
        if self._conn:
            self._conn.close()
            self._conn = None
