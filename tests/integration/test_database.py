"""Тесты слоя БД с мокированным sqlite3 (NFR-02).

По решению команды драйвер ``sqlite3`` полностью подменяется моками: тесты
проверяют, какие команды и миграции выполняет ``Database``.
"""

import sqlite3
from unittest.mock import MagicMock, patch

import pytest

from recipelib.infrastructure.database import MIGRATIONS, SCHEMA_VERSION, Database

pytestmark = pytest.mark.integration


@pytest.fixture
def fake_connection() -> MagicMock:
    connection = MagicMock()
    connection.execute.return_value.fetchone.return_value = None
    return connection


@pytest.fixture
def connect(fake_connection: MagicMock):  # type: ignore[no-untyped-def]
    with patch(
        "recipelib.infrastructure.database.sqlite3.connect", return_value=fake_connection
    ) as mocked:
        yield mocked, fake_connection


def executed_sql(connection: MagicMock) -> list[str]:
    return [call.args[0] for call in connection.execute.call_args_list]


def joined_sql(connection: MagicMock) -> str:
    return "\n".join(executed_sql(connection))


class TestConnect:
    def test_opens_given_path(self, connect) -> None:  # type: ignore[no-untyped-def]
        mocked, _ = connect
        Database("/tmp/recipes.sqlite").connect()
        mocked.assert_called_once_with("/tmp/recipes.sqlite")

    def test_row_factory_is_sqlite_row(self, connect) -> None:  # type: ignore[no-untyped-def]
        _, connection = connect
        Database(":memory:").connect()
        assert connection.row_factory is sqlite3.Row

    def test_wal_is_enabled(self, connect) -> None:  # type: ignore[no-untyped-def]
        _, connection = connect
        Database(":memory:").connect()
        assert "PRAGMA journal_mode = WAL" in executed_sql(connection)

    def test_foreign_keys_are_enabled(self, connect) -> None:  # type: ignore[no-untyped-def]
        _, connection = connect
        Database(":memory:").connect()
        assert "PRAGMA foreign_keys = ON" in executed_sql(connection)


class TestConnectionAccess:
    def test_connection_before_connect_raises(self) -> None:
        with pytest.raises(RuntimeError, match="connect"):
            _ = Database(":memory:").connection

    def test_close_releases_connection(self, connect) -> None:  # type: ignore[no-untyped-def]
        _, connection = connect
        database = Database(":memory:")
        database.connect()
        database.close()
        connection.close.assert_called_once()
        with pytest.raises(RuntimeError):
            _ = database.connection


class TestMigrations:
    def test_migration_count_matches_schema_version(self) -> None:
        assert len(MIGRATIONS) == SCHEMA_VERSION

    def test_creates_all_tables(self, connect) -> None:  # type: ignore[no-untyped-def]
        _, connection = connect
        database = Database(":memory:")
        database.connect()
        database.migrate()
        sql = joined_sql(connection)
        for table in ("recipes", "ingredients", "steps", "tags", "meta"):
            assert f"CREATE TABLE {table}" in sql or f"CREATE TABLE IF NOT EXISTS {table}" in sql

    def test_creates_indexes(self, connect) -> None:  # type: ignore[no-untyped-def]
        _, connection = connect
        database = Database(":memory:")
        database.connect()
        database.migrate()
        assert "CREATE INDEX idx_recipes_added_at" in joined_sql(connection)

    def test_records_schema_version(self, connect) -> None:  # type: ignore[no-untyped-def]
        _, connection = connect
        database = Database(":memory:")
        database.connect()
        database.migrate()
        inserts = [
            call
            for call in connection.execute.call_args_list
            if "INSERT OR REPLACE INTO meta" in call.args[0]
        ]
        assert len(inserts) == SCHEMA_VERSION
        assert inserts[-1].args[1] == (str(SCHEMA_VERSION),)

    def test_commits_after_migrating(self, connect) -> None:  # type: ignore[no-untyped-def]
        _, connection = connect
        database = Database(":memory:")
        database.connect()
        database.migrate()
        connection.commit.assert_called_once()

    def test_skips_migrations_when_schema_is_current(self, connect) -> None:  # type: ignore[no-untyped-def]
        _, connection = connect
        connection.execute.return_value.fetchone.return_value = {"value": str(SCHEMA_VERSION)}
        database = Database(":memory:")
        database.connect()
        database.migrate()
        assert "CREATE TABLE recipes" not in joined_sql(connection)
