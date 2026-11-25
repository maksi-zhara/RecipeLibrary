"""Тесты хранилища черновика с мокированным sqlite3 (FR-07)."""

import json
from unittest.mock import MagicMock

import pytest

from recipelib.domain.import_export import recipe_to_dict
from recipelib.domain.recipe import Ingredient, Recipe
from recipelib.infrastructure.draft_repository import SqliteDraftRepository

pytestmark = pytest.mark.integration


def make_recipe() -> Recipe:
    return Recipe(title="Борщ", ingredients=[Ingredient(name="Свёкла")], steps=["шаг"])


def cursor(*, fetchone=None):  # type: ignore[no-untyped-def]
    fake = MagicMock()
    fake.fetchone.return_value = fetchone
    return fake


class TestSave:
    def test_writes_single_row(self) -> None:
        connection = MagicMock()
        SqliteDraftRepository(connection).save(make_recipe())
        insert = connection.execute.call_args
        assert "INSERT OR REPLACE INTO drafts" in insert.args[0]
        assert insert.args[1][0] == 1

    def test_serializes_recipe(self) -> None:
        connection = MagicMock()
        SqliteDraftRepository(connection).save(make_recipe())
        payload = json.loads(connection.execute.call_args.args[1][1])
        assert payload["title"] == "Борщ"

    def test_runs_in_transaction(self) -> None:
        connection = MagicMock()
        SqliteDraftRepository(connection).save(make_recipe())
        connection.__enter__.assert_called_once()


class TestLoad:
    def test_returns_none_when_empty(self) -> None:
        connection = MagicMock()
        connection.execute.return_value = cursor(fetchone=None)
        assert SqliteDraftRepository(connection).load() is None

    def test_restores_recipe(self) -> None:
        connection = MagicMock()
        payload = json.dumps(recipe_to_dict(make_recipe()), ensure_ascii=False)
        connection.execute.return_value = cursor(fetchone={"payload": payload})
        restored = SqliteDraftRepository(connection).load()
        assert restored is not None
        assert restored.title == "Борщ"


class TestClear:
    def test_deletes_row(self) -> None:
        connection = MagicMock()
        SqliteDraftRepository(connection).clear()
        assert "DELETE FROM drafts" in connection.execute.call_args.args[0]

    def test_runs_in_transaction(self) -> None:
        connection = MagicMock()
        SqliteDraftRepository(connection).clear()
        connection.__enter__.assert_called_once()
