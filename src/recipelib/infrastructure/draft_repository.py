"""Хранилище черновика редактируемого рецепта (FR-07).

Черновик один: он перезаписывается при каждом автосохранении. Сериализуется
тем же способом, что и экспорт (JSON-представление рецепта).
"""

import json
import sqlite3

from recipelib.domain.import_export import recipe_from_dict, recipe_to_dict
from recipelib.domain.recipe import Recipe

_DRAFT_ID = 1


class SqliteDraftRepository:
    """Черновик в таблице ``drafts`` (одна строка)."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def save(self, recipe: Recipe) -> None:
        payload = json.dumps(recipe_to_dict(recipe), ensure_ascii=False)
        with self._connection:
            self._connection.execute(
                "INSERT OR REPLACE INTO drafts (id, payload) VALUES (?, ?)",
                (_DRAFT_ID, payload),
            )

    def load(self) -> Recipe | None:
        row = self._connection.execute(
            "SELECT payload FROM drafts WHERE id = ?", (_DRAFT_ID,)
        ).fetchone()
        if row is None:
            return None
        return recipe_from_dict(json.loads(row["payload"]))

    def clear(self) -> None:
        with self._connection:
            self._connection.execute("DELETE FROM drafts WHERE id = ?", (_DRAFT_ID,))
