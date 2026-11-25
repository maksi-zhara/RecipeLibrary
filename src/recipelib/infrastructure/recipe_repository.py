"""Репозиторий рецептов поверх SQLite (NFR-02).

Отвечает за отображение между доменной моделью ``Recipe`` и таблицами
``recipes`` / ``ingredients`` / ``steps`` / ``tags``.

Чтение списков выполняется групповыми выборками (по одной на дочернюю таблицу),
чтобы не порождать N+1 запросов при больших коллекциях (NFR-01).
"""

import sqlite3
from datetime import datetime

from recipelib.domain.normalization import normalize
from recipelib.domain.recipe import Ingredient, Recipe
from recipelib.domain.search_index import build_search_text

_RECIPE_COLUMNS = (
    "title, category, cooking_time, servings, note, photo_name, "
    "added_at, is_favorite, is_deleted, search_text"
)
_SELECT_COLUMNS = f"id, {_RECIPE_COLUMNS}"

_INGREDIENTS_QUERY = (
    "SELECT recipe_id, name, amount, unit FROM ingredients ORDER BY recipe_id, position"
)
_STEPS_QUERY = "SELECT recipe_id, text FROM steps ORDER BY recipe_id, position"
_TAGS_QUERY = "SELECT recipe_id, name FROM tags ORDER BY recipe_id, name"


class RecipeRepository:
    """CRUD-доступ к рецептам."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def add(self, recipe: Recipe) -> int:
        """Вставить рецепт и вернуть присвоенный идентификатор (атомарно)."""
        with self._connection:
            cursor = self._connection.execute(
                f"INSERT INTO recipes ({_RECIPE_COLUMNS}) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                _recipe_params(recipe),
            )
            recipe_id = cursor.lastrowid
            if recipe_id is None:
                raise RuntimeError("SQLite не вернул идентификатор вставленной строки")
            self._insert_children(recipe_id, recipe)
        return recipe_id

    def get(self, recipe_id: int) -> Recipe | None:
        """Вернуть рецепт по идентификатору или ``None``."""
        row = self._connection.execute(
            f"SELECT {_SELECT_COLUMNS} FROM recipes WHERE id = ?", (recipe_id,)
        ).fetchone()
        if row is None:
            return None
        ingredients, steps, tags = self._children_for(recipe_id)
        return self._build(row, ingredients, steps, tags)

    def list_all(self, *, include_deleted: bool = False) -> list[Recipe]:
        """Вернуть рецепты; по умолчанию без корзины."""
        where = "" if include_deleted else " WHERE is_deleted = 0"
        return self._load(where)

    def find_ids_by_text(self, query: str) -> list[int]:
        """Идентификаторы неудалённых рецептов, чей поисковый текст содержит запрос (FR-04).

        Пустой запрос возвращает все рецепты. Спецсимволы LIKE экранируются.
        """
        needle = normalize(query)
        if not needle:
            rows = self._connection.execute(
                "SELECT id FROM recipes WHERE is_deleted = 0"
            ).fetchall()
        else:
            rows = self._connection.execute(
                "SELECT id FROM recipes WHERE is_deleted = 0 AND search_text LIKE ? ESCAPE '\\'",
                (f"%{_escape_like(needle)}%",),
            ).fetchall()
        return [int(row["id"]) for row in rows]

    def soft_delete(self, recipe_id: int) -> None:
        """Переместить рецепт в корзину (FR-08)."""
        with self._connection:
            self._connection.execute("UPDATE recipes SET is_deleted = 1 WHERE id = ?", (recipe_id,))

    def restore(self, recipe_id: int) -> None:
        """Восстановить рецепт из корзины (FR-08)."""
        with self._connection:
            self._connection.execute("UPDATE recipes SET is_deleted = 0 WHERE id = ?", (recipe_id,))

    def set_favorite(self, recipe_id: int, is_favorite: bool) -> None:
        """Отметить или снять отметку «Избранное» (FR-09)."""
        with self._connection:
            self._connection.execute(
                "UPDATE recipes SET is_favorite = ? WHERE id = ?", (int(is_favorite), recipe_id)
            )

    def list_favorites(self) -> list[Recipe]:
        """Избранные рецепты, без корзины (FR-09)."""
        return self._load(" WHERE is_deleted = 0 AND is_favorite = 1")

    def list_trash(self) -> list[Recipe]:
        """Рецепты в корзине (FR-08)."""
        return self._load(" WHERE is_deleted = 1")

    def update(self, recipe_id: int, recipe: Recipe) -> None:
        """Заменить поля рецепта и его дочерние записи (атомарно)."""
        with self._connection:
            self._connection.execute(
                "UPDATE recipes SET "
                "title = ?, category = ?, cooking_time = ?, servings = ?, note = ?, "
                "photo_name = ?, added_at = ?, is_favorite = ?, is_deleted = ?, search_text = ? "
                "WHERE id = ?",
                (*_recipe_params(recipe), recipe_id),
            )
            for table in ("ingredients", "steps", "tags"):
                self._connection.execute(f"DELETE FROM {table} WHERE recipe_id = ?", (recipe_id,))
            self._insert_children(recipe_id, recipe)

    def delete(self, recipe_id: int) -> None:
        """Удалить рецепт (дочерние записи уходят каскадом)."""
        with self._connection:
            self._connection.execute("DELETE FROM recipes WHERE id = ?", (recipe_id,))

    def _load(self, where: str) -> list[Recipe]:
        rows = self._connection.execute(f"SELECT {_SELECT_COLUMNS} FROM recipes{where}").fetchall()
        ingredients = self._group(_INGREDIENTS_QUERY)
        steps = self._group(_STEPS_QUERY)
        tags = self._group(_TAGS_QUERY)
        return [
            self._build(
                row,
                ingredients.get(int(row["id"]), []),
                steps.get(int(row["id"]), []),
                tags.get(int(row["id"]), []),
            )
            for row in rows
        ]

    def _group(self, query: str) -> dict[int, list[sqlite3.Row]]:
        grouped: dict[int, list[sqlite3.Row]] = {}
        for row in self._connection.execute(query).fetchall():
            grouped.setdefault(int(row["recipe_id"]), []).append(row)
        return grouped

    def _children_for(
        self, recipe_id: int
    ) -> tuple[list[sqlite3.Row], list[sqlite3.Row], list[sqlite3.Row]]:
        ingredients = self._connection.execute(
            "SELECT name, amount, unit FROM ingredients WHERE recipe_id = ? ORDER BY position",
            (recipe_id,),
        ).fetchall()
        steps = self._connection.execute(
            "SELECT text FROM steps WHERE recipe_id = ? ORDER BY position", (recipe_id,)
        ).fetchall()
        tags = self._connection.execute(
            "SELECT name FROM tags WHERE recipe_id = ? ORDER BY name", (recipe_id,)
        ).fetchall()
        return ingredients, steps, tags

    def _insert_children(self, recipe_id: int, recipe: Recipe) -> None:
        if recipe.ingredients:
            self._connection.executemany(
                "INSERT INTO ingredients (recipe_id, position, name, amount, unit) "
                "VALUES (?, ?, ?, ?, ?)",
                [
                    (recipe_id, position, item.name, item.amount, item.unit)
                    for position, item in enumerate(recipe.ingredients)
                ],
            )
        if recipe.steps:
            self._connection.executemany(
                "INSERT INTO steps (recipe_id, position, text) VALUES (?, ?, ?)",
                [(recipe_id, position, text) for position, text in enumerate(recipe.steps)],
            )
        if recipe.tags:
            self._connection.executemany(
                "INSERT INTO tags (recipe_id, name) VALUES (?, ?)",
                [(recipe_id, tag) for tag in recipe.tags],
            )

    def _build(
        self,
        row: sqlite3.Row,
        ingredient_rows: list[sqlite3.Row],
        step_rows: list[sqlite3.Row],
        tag_rows: list[sqlite3.Row],
    ) -> Recipe:
        added_at = row["added_at"]
        return Recipe(
            id=int(row["id"]),
            title=row["title"],
            ingredients=[
                Ingredient(name=item["name"], amount=item["amount"], unit=item["unit"])
                for item in ingredient_rows
            ],
            steps=[item["text"] for item in step_rows],
            tags=[item["name"] for item in tag_rows],
            category=row["category"],
            cooking_time=row["cooking_time"],
            servings=row["servings"],
            photo_path=row["photo_name"],
            note=row["note"],
            added_at=datetime.fromisoformat(added_at) if added_at else None,
            is_favorite=bool(row["is_favorite"]),
            is_deleted=bool(row["is_deleted"]),
        )


def _escape_like(value: str) -> str:
    """Экранировать спецсимволы LIKE (``%`` и ``_``) для использования с ESCAPE."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _recipe_params(recipe: Recipe) -> tuple[object, ...]:
    return (
        recipe.title,
        recipe.category,
        recipe.cooking_time,
        recipe.servings,
        recipe.note,
        recipe.photo_path,
        recipe.added_at.isoformat() if recipe.added_at else None,
        int(recipe.is_favorite),
        int(recipe.is_deleted),
        build_search_text(recipe),
    )
