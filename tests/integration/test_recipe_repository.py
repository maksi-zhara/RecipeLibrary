"""Тесты репозитория рецептов с мокированным sqlite3 (NFR-02).

Драйвер подменяется моками: тесты проверяют, какие SQL-команды выполняет
репозиторий и какие параметры передаёт.
"""

from datetime import datetime
from unittest.mock import MagicMock

import pytest

from recipelib.domain.recipe import Ingredient, Recipe
from recipelib.infrastructure.recipe_repository import RecipeRepository

pytestmark = pytest.mark.integration


def cursor(*, fetchone=None, fetchall=None, lastrowid=1):  # type: ignore[no-untyped-def]
    fake = MagicMock()
    fake.fetchone.return_value = fetchone
    fake.fetchall.return_value = fetchall
    fake.lastrowid = lastrowid
    return fake


def make_recipe(**overrides: object) -> Recipe:
    base: dict[str, object] = {
        "title": "Борщ",
        "ingredients": [Ingredient(name="Свёкла", amount=200, unit="г")],
        "steps": ["Нарезать овощи"],
        "tags": ["суп"],
    }
    base.update(overrides)
    return Recipe(**base)  # type: ignore[arg-type]


def row(**overrides: object) -> dict[str, object]:
    base: dict[str, object] = {
        "id": 1,
        "title": "Борщ",
        "category": "Супы",
        "cooking_time": 40,
        "servings": 4,
        "note": None,
        "photo_name": None,
        "added_at": "2024-01-01T12:00:00",
        "is_favorite": 1,
        "is_deleted": 0,
    }
    base.update(overrides)
    return base


def statements(connection: MagicMock, prefix: str) -> list[object]:
    return [call for call in connection.execute.call_args_list if call.args[0].startswith(prefix)]


class TestAdd:
    def test_returns_assigned_id(self) -> None:
        connection = MagicMock()
        connection.execute.return_value = cursor(lastrowid=7)
        assert RecipeRepository(connection).add(make_recipe()) == 7

    def test_inserts_row_with_search_text(self) -> None:
        connection = MagicMock()
        connection.execute.return_value = cursor(lastrowid=1)
        RecipeRepository(connection).add(make_recipe())
        insert = statements(connection, "INSERT INTO recipes")[0]
        params = insert.args[1]
        assert params[0] == "Борщ"
        assert params[-1] == "борщ свекла суп"

    def test_inserts_children(self) -> None:
        connection = MagicMock()
        connection.execute.return_value = cursor(lastrowid=1)
        RecipeRepository(connection).add(make_recipe())
        assert connection.executemany.call_count == 3

    def test_skips_empty_children(self) -> None:
        connection = MagicMock()
        connection.execute.return_value = cursor(lastrowid=1)
        RecipeRepository(connection).add(make_recipe(tags=[]))
        assert connection.executemany.call_count == 2

    def test_child_positions_are_sequential(self) -> None:
        connection = MagicMock()
        connection.execute.return_value = cursor(lastrowid=1)
        RecipeRepository(connection).add(make_recipe(steps=["a", "b"]))
        steps_call = next(
            call
            for call in connection.executemany.call_args_list
            if "INSERT INTO steps" in call.args[0]
        )
        assert [item[1] for item in steps_call.args[1]] == [0, 1]


class TestGet:
    def test_missing_returns_none(self) -> None:
        connection = MagicMock()
        connection.execute.return_value = cursor(fetchone=None)
        assert RecipeRepository(connection).get(1) is None

    def test_builds_recipe_from_rows(self) -> None:
        connection = MagicMock()
        connection.execute.side_effect = [
            cursor(fetchone=row()),
            cursor(fetchall=[{"name": "Свёкла", "amount": 200.0, "unit": "г"}]),
            cursor(fetchall=[{"text": "Нарезать"}]),
            cursor(fetchall=[{"name": "суп"}]),
        ]
        recipe = RecipeRepository(connection).get(1)
        assert recipe is not None
        assert recipe.id == 1
        assert recipe.title == "Борщ"
        assert recipe.ingredients == [Ingredient(name="Свёкла", amount=200.0, unit="г")]
        assert recipe.steps == ["Нарезать"]
        assert recipe.tags == ["суп"]
        assert recipe.added_at == datetime(2024, 1, 1, 12, 0)
        assert recipe.is_favorite is True
        assert recipe.is_deleted is False


class TestListAll:
    def test_excludes_deleted_by_default(self) -> None:
        connection = MagicMock()
        connection.execute.return_value = cursor(fetchall=[])
        RecipeRepository(connection).list_all()
        assert "is_deleted = 0" in statements(connection, "SELECT")[0].args[0]

    def test_include_deleted_drops_filter(self) -> None:
        connection = MagicMock()
        connection.execute.return_value = cursor(fetchall=[])
        RecipeRepository(connection).list_all(include_deleted=True)
        assert "is_deleted = 0" not in statements(connection, "SELECT")[0].args[0]

    def test_maps_each_row(self) -> None:
        connection = MagicMock()
        connection.execute.side_effect = [
            cursor(fetchall=[row(id=1), row(id=2, title="Щи")]),
            *[cursor(fetchall=[]) for _ in range(6)],
        ]
        recipes = RecipeRepository(connection).list_all()
        assert [recipe.title for recipe in recipes] == ["Борщ", "Щи"]


class TestUpdate:
    def test_updates_recipe_row(self) -> None:
        connection = MagicMock()
        RecipeRepository(connection).update(5, make_recipe())
        update = statements(connection, "UPDATE recipes")[0]
        assert update.args[1][-1] == 5

    def test_replaces_children(self) -> None:
        connection = MagicMock()
        RecipeRepository(connection).update(5, make_recipe())
        deletes = statements(connection, "DELETE FROM")
        assert {call.args[0].split()[2] for call in deletes} == {
            "ingredients",
            "steps",
            "tags",
        }
        assert connection.executemany.call_count == 3


class TestDelete:
    def test_executes_delete(self) -> None:
        connection = MagicMock()
        RecipeRepository(connection).delete(9)
        delete = statements(connection, "DELETE FROM recipes")[0]
        assert delete.args[1] == (9,)


class TestFindIdsByText:
    def test_returns_ids(self) -> None:
        connection = MagicMock()
        connection.execute.return_value = cursor(fetchall=[{"id": 1}, {"id": 2}])
        assert RecipeRepository(connection).find_ids_by_text("борщ") == [1, 2]

    def test_normalizes_query(self) -> None:
        connection = MagicMock()
        connection.execute.return_value = cursor(fetchall=[])
        RecipeRepository(connection).find_ids_by_text("Свёкла")
        assert connection.execute.call_args.args[1] == ("%свекла%",)

    def test_escapes_like_wildcards(self) -> None:
        connection = MagicMock()
        connection.execute.return_value = cursor(fetchall=[])
        RecipeRepository(connection).find_ids_by_text("100%_x")
        assert connection.execute.call_args.args[1] == ("%100\\%\\_x%",)

    def test_empty_query_selects_all_without_like(self) -> None:
        connection = MagicMock()
        connection.execute.return_value = cursor(fetchall=[])
        RecipeRepository(connection).find_ids_by_text("   ")
        sql = connection.execute.call_args.args[0]
        assert "LIKE" not in sql
        assert "is_deleted = 0" in sql

    def test_excludes_deleted(self) -> None:
        connection = MagicMock()
        connection.execute.return_value = cursor(fetchall=[])
        RecipeRepository(connection).find_ids_by_text("борщ")
        assert "is_deleted = 0" in connection.execute.call_args.args[0]


class TestTransactions:
    def test_add_runs_in_transaction(self) -> None:
        connection = MagicMock()
        connection.execute.return_value = cursor(lastrowid=1)
        RecipeRepository(connection).add(make_recipe())
        connection.__enter__.assert_called_once()
        connection.__exit__.assert_called_once()

    def test_update_runs_in_transaction(self) -> None:
        connection = MagicMock()
        RecipeRepository(connection).update(1, make_recipe())
        connection.__enter__.assert_called_once()

    def test_delete_runs_in_transaction(self) -> None:
        connection = MagicMock()
        RecipeRepository(connection).delete(1)
        connection.__enter__.assert_called_once()

    def test_soft_delete_runs_in_transaction(self) -> None:
        connection = MagicMock()
        RecipeRepository(connection).soft_delete(1)
        connection.__enter__.assert_called_once()

    def test_reads_do_not_open_transaction(self) -> None:
        connection = MagicMock()
        connection.execute.return_value = cursor(fetchall=[])
        RecipeRepository(connection).list_all()
        connection.__enter__.assert_not_called()


class TestTrashAndFavorites:
    def test_soft_delete_marks_deleted(self) -> None:
        connection = MagicMock()
        RecipeRepository(connection).soft_delete(3)
        update = statements(connection, "UPDATE recipes SET is_deleted = 1")[0]
        assert update.args[1] == (3,)

    def test_restore_clears_deleted(self) -> None:
        connection = MagicMock()
        RecipeRepository(connection).restore(3)
        update = statements(connection, "UPDATE recipes SET is_deleted = 0")[0]
        assert update.args[1] == (3,)

    def test_set_favorite_stores_flag(self) -> None:
        connection = MagicMock()
        RecipeRepository(connection).set_favorite(3, True)
        update = statements(connection, "UPDATE recipes SET is_favorite")[0]
        assert update.args[1] == (1, 3)

    def test_list_favorites_filters_by_flag(self) -> None:
        connection = MagicMock()
        connection.execute.return_value = cursor(fetchall=[])
        RecipeRepository(connection).list_favorites()
        sql = statements(connection, "SELECT")[0].args[0]
        assert "is_favorite = 1" in sql
        assert "is_deleted = 0" in sql

    def test_list_trash_filters_by_deleted(self) -> None:
        connection = MagicMock()
        connection.execute.return_value = cursor(fetchall=[])
        RecipeRepository(connection).list_trash()
        assert "is_deleted = 1" in statements(connection, "SELECT")[0].args[0]
