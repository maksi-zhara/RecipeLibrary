"""Тесты производительности на 10 000 рецептов (NFR-01).

Тестовый ПК: 4 ядра, 8 ГБ ОЗУ, SSD. Открытие списка — не более 1 с, поиск —
не более 2 с.
"""

import time
from pathlib import Path

import pytest

from recipelib.application.recipe_service import RecipeService
from recipelib.infrastructure.database import Database
from recipelib.infrastructure.recipe_repository import RecipeRepository

pytestmark = [pytest.mark.integration, pytest.mark.perf]

RECIPE_COUNT = 10_000


def seed(connection, count: int) -> None:  # type: ignore[no-untyped-def]
    recipes = [
        (
            f"Рецепт {i}",
            "Супы",
            30,
            4,
            None,
            None,
            "2024-01-01T00:00:00",
            0,
            0,
            f"рецепт {i} свекла суп",
        )
        for i in range(1, count + 1)
    ]
    connection.executemany(
        "INSERT INTO recipes (title, category, cooking_time, servings, note, photo_name, "
        "added_at, is_favorite, is_deleted, search_text) VALUES (?,?,?,?,?,?,?,?,?,?)",
        recipes,
    )
    connection.executemany(
        "INSERT INTO ingredients (recipe_id, position, name, amount, unit) VALUES (?,?,?,?,?)",
        [(i, 0, "Свёкла", 200.0, "г") for i in range(1, count + 1)],
    )
    connection.executemany(
        "INSERT INTO steps (recipe_id, position, text) VALUES (?,?,?)",
        [(i, 0, "Нарезать") for i in range(1, count + 1)],
    )
    connection.executemany(
        "INSERT INTO tags (recipe_id, name) VALUES (?,?)",
        [(i, "суп") for i in range(1, count + 1)],
    )
    connection.commit()


@pytest.fixture
def repository(tmp_path: Path):  # type: ignore[no-untyped-def]
    database = Database(tmp_path / "recipes.sqlite")
    database.connect()
    database.migrate()
    seed(database.connection, RECIPE_COUNT)
    yield RecipeRepository(database.connection)
    database.close()


def test_list_all_under_one_second(repository: RecipeRepository) -> None:
    start = time.perf_counter()
    recipes = repository.list_all()
    elapsed = time.perf_counter() - start
    assert len(recipes) == RECIPE_COUNT
    assert elapsed < 1.0, f"открытие списка заняло {elapsed:.3f} с"


def test_text_search_under_two_seconds(repository: RecipeRepository) -> None:
    start = time.perf_counter()
    ids = repository.find_ids_by_text("свекла")
    elapsed = time.perf_counter() - start
    assert len(ids) == RECIPE_COUNT
    assert elapsed < 2.0, f"поиск занял {elapsed:.3f} с"


def test_list_refresh_under_half_second(tmp_path: Path) -> None:
    """Отклик на действие пользователя — не более 0,5 с (NFR-06)."""
    database = Database(tmp_path / "small.sqlite")
    database.connect()
    database.migrate()
    seed(database.connection, 1000)
    try:
        service = RecipeService(RecipeRepository(database.connection))
        start = time.perf_counter()
        recipes = service.search(query="рецепт 1")
        elapsed = time.perf_counter() - start
        assert recipes
        assert elapsed < 0.5, f"обновление списка заняло {elapsed:.3f} с"
    finally:
        database.close()
