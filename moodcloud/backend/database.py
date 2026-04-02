from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Any, Optional

from schema import InterventionLog, MoodEntry


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "moodcloud.db"


class DatabaseManager:
    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = db_path
        self._ensure_data_dir()

    def _ensure_data_dir(self) -> None:
        os.makedirs(self.db_path.parent, exist_ok=True)

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def init_db(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS mood_entries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    mood TEXT NOT NULL,
                    stress_level INTEGER NOT NULL CHECK(stress_level BETWEEN 1 AND 5),
                    energy_level INTEGER NOT NULL CHECK(energy_level BETWEEN 1 AND 5),
                    note TEXT
                );
                CREATE TABLE IF NOT EXISTS intervention_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    mood_entry_id INTEGER NOT NULL,
                    timestamp TEXT NOT NULL,
                    suggestion_name TEXT NOT NULL,
                    selected INTEGER NOT NULL CHECK(selected IN (0, 1)),
                    helpful INTEGER CHECK(helpful IN (0, 1)),
                    completed INTEGER NOT NULL CHECK(completed IN (0, 1)),
                    duration_seconds INTEGER,
                    journal_prompt_text TEXT,
                    copied_from_optional_note INTEGER NOT NULL DEFAULT 0 CHECK(copied_from_optional_note IN (0, 1)),
                    FOREIGN KEY (mood_entry_id) REFERENCES mood_entries(id) ON DELETE CASCADE
                );
                """
            )

    def insert_mood_entry(self, entry: MoodEntry) -> int:
        with self.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO mood_entries (timestamp, mood, stress_level, energy_level, note)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    entry.timestamp,
                    entry.mood,
                    entry.stress_level,
                    entry.energy_level,
                    entry.note,
                ),
            )
            return int(cursor.lastrowid)

    def insert_intervention_log(self, log: InterventionLog) -> int:
        with self.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO intervention_logs (
                    mood_entry_id,
                    timestamp,
                    suggestion_name,
                    selected,
                    helpful,
                    completed,
                    duration_seconds
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    log.mood_entry_id,
                    log.timestamp,
                    log.suggestion_name,
                    int(log.selected),
                    None if log.helpful is None else int(log.helpful),
                    int(log.completed),
                    log.duration_seconds,
                ),
            )
            return int(cursor.lastrowid)

    def get_all_mood_entries(self) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM mood_entries
                ORDER BY timestamp DESC
                """
            ).fetchall()
            return [dict(row) for row in rows]

    def get_recent_mood_entries(self, limit: int = 20) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM mood_entries
                ORDER BY timestamp DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
            return [dict(row) for row in rows]

    def get_intervention_logs_for_entry(self, mood_entry_id: int) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM intervention_logs
                WHERE mood_entry_id = ?
                ORDER BY timestamp DESC
                """,
                (mood_entry_id,),
            ).fetchall()
            return [dict(row) for row in rows]

    def get_all_intervention_logs(self) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM intervention_logs
                ORDER BY timestamp DESC
                """
            ).fetchall()
            return [dict(row) for row in rows]

    def get_helpfulness_stats(self) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT
                    suggestion_name,
                    COUNT(*) AS total_times_shown,
                    SUM(CASE WHEN selected = 1 THEN 1 ELSE 0 END) AS total_selected,
                    SUM(CASE WHEN helpful = 1 THEN 1 ELSE 0 END) AS total_helpful
                FROM intervention_logs
                GROUP BY suggestion_name
                ORDER BY total_helpful DESC, total_selected DESC, total_times_shown DESC
                """
            ).fetchall()
            return [dict(row) for row in rows]

    def get_mood_history(self, mood: Optional[str] = None) -> list[dict[str, Any]]:
        with self.connect() as conn:
            if mood:
                rows = conn.execute(
                    """
                    SELECT *
                    FROM mood_entries
                    WHERE mood = ?
                    ORDER BY timestamp DESC
                    """,
                    (mood.strip().lower(),),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT *
                    FROM mood_entries
                    ORDER BY timestamp DESC
                    """
                ).fetchall()

            return [dict(row) for row in rows]
        
        def get_journal_entries(self) -> list[dict[str, Any]]:
            with self.connect() as conn:
                rows = conn.execute(
                    """
                    SELECT
                        il.id,
                        il.timestamp,
                        il.suggestion_name,
                        il.journal_prompt_text,
                        il.copied_from_optional_note,
                        me.mood,
                        me.note AS optional_note,
                        me.stress_level,
                        me.energy_level
                    FROM intervention_logs il
                    JOIN mood_entries me ON me.id = il.mood_entry_id
                    WHERE il.journal_prompt_text IS NOT NULL
                    ORDER BY il.timestamp DESC
                    """
                ).fetchall()
            return [dict(row) for row in rows]