import json
import sqlite3
from pathlib import Path
from typing import Optional

from backend.models.schemas import GameState


class Database:
    """SQLite persistence layer for game sessions."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = str(db_path)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        conn = self._connect()
        try:
            with conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS sessions (
                        session_id TEXT PRIMARY KEY,
                        state_json TEXT NOT NULL,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
        finally:
            conn.close()

    def save_session(self, session_id: str, state: GameState) -> None:
        state_json = state.model_dump_json()
        conn = self._connect()
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO sessions (session_id, state_json, updated_at)
                    VALUES (?, ?, CURRENT_TIMESTAMP)
                    ON CONFLICT(session_id) DO UPDATE SET
                        state_json = excluded.state_json,
                        updated_at = CURRENT_TIMESTAMP
                    """,
                    (session_id, state_json),
                )
        finally:
            conn.close()

    def load_session(self, session_id: str) -> Optional[GameState]:
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT state_json FROM sessions WHERE session_id = ?",
                (session_id,),
            ).fetchone()
        finally:
            conn.close()
        if row is None:
            return None
        return GameState.model_validate(json.loads(row["state_json"]))

    def delete_session(self, session_id: str) -> None:
        conn = self._connect()
        try:
            with conn:
                conn.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
        finally:
            conn.close()
