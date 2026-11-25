"""Подключение к SQLite и миграции схемы (NFR-02).

Данные хранятся в одном файле SQLite. При подключении включаются режим WAL и
внешние ключи; версия схемы хранится в служебной таблице ``meta``.
"""

import sqlite3
from pathlib import Path

SCHEMA_VERSION = 2

# Миграция с индексом i переводит схему из версии i в версию i + 1.
MIGRATIONS: tuple[tuple[str, ...], ...] = (
    (
        """
        CREATE TABLE recipes (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            title        TEXT    NOT NULL,
            category     TEXT    NOT NULL,
            cooking_time INTEGER,
            servings     INTEGER NOT NULL,
            note         TEXT,
            photo_name   TEXT,
            added_at     TEXT,
            is_favorite  INTEGER NOT NULL DEFAULT 0,
            is_deleted   INTEGER NOT NULL DEFAULT 0,
            search_text  TEXT    NOT NULL
        )
        """,
        """
        CREATE TABLE ingredients (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            recipe_id INTEGER NOT NULL REFERENCES recipes(id) ON DELETE CASCADE,
            position  INTEGER NOT NULL,
            name      TEXT    NOT NULL,
            amount    REAL,
            unit      TEXT    NOT NULL
        )
        """,
        """
        CREATE TABLE steps (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            recipe_id INTEGER NOT NULL REFERENCES recipes(id) ON DELETE CASCADE,
            position  INTEGER NOT NULL,
            text      TEXT    NOT NULL
        )
        """,
        """
        CREATE TABLE tags (
            recipe_id INTEGER NOT NULL REFERENCES recipes(id) ON DELETE CASCADE,
            name      TEXT    NOT NULL,
            PRIMARY KEY (recipe_id, name)
        )
        """,
        "CREATE INDEX idx_recipes_added_at ON recipes(added_at)",
        "CREATE INDEX idx_recipes_category ON recipes(category)",
        "CREATE INDEX idx_recipes_deleted ON recipes(is_deleted)",
    ),
    (
        """
        CREATE TABLE drafts (
            id      INTEGER PRIMARY KEY CHECK (id = 1),
            payload TEXT NOT NULL
        )
        """,
    ),
)


class Database:
    """Владеет соединением SQLite и применяет миграции схемы."""

    def __init__(self, path: str | Path) -> None:
        self.path = str(path)
        self._connection: sqlite3.Connection | None = None

    def connect(self) -> sqlite3.Connection:
        """Открыть соединение и включить нужные режимы."""
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA journal_mode = WAL")
        connection.execute("PRAGMA foreign_keys = ON")
        self._connection = connection
        return connection

    @property
    def connection(self) -> sqlite3.Connection:
        if self._connection is None:
            raise RuntimeError("Соединение не открыто: вызовите connect()")
        return self._connection

    def close(self) -> None:
        if self._connection is not None:
            self._connection.close()
            self._connection = None

    def migrate(self) -> None:
        """Применить неприменённые миграции и зафиксировать версию схемы."""
        connection = self.connection
        for version in range(self._current_version(connection) + 1, SCHEMA_VERSION + 1):
            for statement in MIGRATIONS[version - 1]:
                connection.execute(statement)
            connection.execute(
                "INSERT OR REPLACE INTO meta(key, value) VALUES ('schema_version', ?)",
                (str(version),),
            )
        connection.commit()

    @staticmethod
    def _current_version(connection: sqlite3.Connection) -> int:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
        )
        row = connection.execute("SELECT value FROM meta WHERE key = 'schema_version'").fetchone()
        return int(row["value"]) if row else 0
