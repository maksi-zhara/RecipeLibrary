"""Реальные тесты хранения на настоящем SQLite (NFR-02, NFR-04).

Мок-тесты проверяют, какие команды выполняются, но не проверяют фактическую
работу SQLite. Здесь используется реальный движок на временном файле: это
единственный способ убедиться в атомарности записей и корректности SQL.
"""

from datetime import datetime
from pathlib import Path

import pytest

from recipelib.domain.recipe import Ingredient, Recipe
from recipelib.infrastructure.database import Database
from recipelib.infrastructure.recipe_repository import RecipeRepository

pytestmark = pytest.mark.integration


def make_recipe(title: str = "Борщ", **overrides: object) -> Recipe:
    base: dict[str, object] = {
        "title": title,
        "ingredients": [Ingredient(name="Свёкла", amount=200, unit="г")],
        "steps": ["Нарезать", "Варить"],
        "category": "Супы",
        "tags": ["суп"],
        "cooking_time": 40,
        "added_at": datetime(2024, 1, 1, 12, 0),
    }
    base.update(overrides)
    return Recipe(**base)  # type: ignore[arg-type]


@pytest.fixture
def database(tmp_path: Path):  # type: ignore[no-untyped-def]
    db = Database(tmp_path / "recipes.sqlite")
    db.connect()
    db.migrate()
    yield db
    db.close()


class TestRoundTrip:
    def test_saved_recipe_is_returned_unchanged(self, database: Database) -> None:
        repository = RecipeRepository(database.connection)
        recipe_id = repository.add(make_recipe())
        assert repository.get(recipe_id) == make_recipe(id=recipe_id)

    def test_update_replaces_all_fields(self, database: Database) -> None:
        repository = RecipeRepository(database.connection)
        recipe_id = repository.add(make_recipe())
        updated = make_recipe(title="Щи", tags=["щи"], servings=2)
        repository.update(recipe_id, updated)
        stored = repository.get(recipe_id)
        assert stored is not None
        assert (stored.title, stored.tags, stored.servings) == ("Щи", ["щи"], 2)

    def test_delete_removes_recipe(self, database: Database) -> None:
        repository = RecipeRepository(database.connection)
        recipe_id = repository.add(make_recipe())
        repository.delete(recipe_id)
        assert repository.get(recipe_id) is None

    def test_deleting_recipe_removes_children(self, database: Database) -> None:
        repository = RecipeRepository(database.connection)
        recipe_id = repository.add(make_recipe())
        repository.delete(recipe_id)
        rows = database.connection.execute(
            "SELECT COUNT(*) FROM ingredients WHERE recipe_id = ?", (recipe_id,)
        ).fetchone()
        assert rows[0] == 0


class TestConfiguration:
    def test_wal_mode_is_enabled(self, database: Database) -> None:
        mode = database.connection.execute("PRAGMA journal_mode").fetchone()[0]
        assert mode == "wal"

    def test_foreign_keys_are_enforced(self, database: Database) -> None:
        enabled = database.connection.execute("PRAGMA foreign_keys").fetchone()[0]
        assert enabled == 1


class TestCrashSafety:
    def test_uncommitted_write_is_rolled_back(self, tmp_path: Path) -> None:
        path = tmp_path / "recipes.sqlite"
        database = Database(path)
        connection = database.connect()
        database.migrate()
        repository = RecipeRepository(connection)
        good_id = repository.add(make_recipe("Борщ"))

        # Имитация обрыва: незавершённая запись без commit.
        connection.execute(
            "INSERT INTO recipes (title, category, servings, search_text) "
            "VALUES ('Черновик', 'Без категории', 4, 'черновик')"
        )
        connection.close()  # закрытие без commit откатывает транзакцию

        reopened = Database(path)
        reopened.connect()
        reopened.migrate()
        try:
            stored = RecipeRepository(reopened.connection).list_all()
            assert [recipe.title for recipe in stored] == ["Борщ"]
            assert RecipeRepository(reopened.connection).get(good_id) is not None
        finally:
            reopened.close()
