"""Сортировка списка рецептов (FR-06).

Основной ключ — название, дата добавления или время приготовления; направление
задаётся параметром. При равных значениях основного ключа применяется вторичный
ключ — название по возрастанию (в том числе при убывании основного).

Рецепты без значения ключа (например, без времени приготовления) помещаются в
конец списка независимо от направления.
"""

from collections.abc import Callable, Sequence
from enum import StrEnum
from typing import Any

from recipelib.domain.recipe import Recipe


class SortKey(StrEnum):
    """Поле, по которому сортируется список."""

    TITLE = "title"
    ADDED_AT = "added_at"
    COOKING_TIME = "cooking_time"


def _primary_key(key: SortKey) -> Callable[[Recipe], Any]:
    if key is SortKey.TITLE:
        return lambda recipe: recipe.title.casefold()
    if key is SortKey.ADDED_AT:
        return lambda recipe: recipe.added_at
    if key is SortKey.COOKING_TIME:
        return lambda recipe: recipe.cooking_time
    raise ValueError(f"Неизвестный ключ сортировки: {key}")


def sort_recipes(
    recipes: Sequence[Recipe],
    key: SortKey = SortKey.ADDED_AT,
    descending: bool = True,
) -> list[Recipe]:
    """Отсортировать рецепты, не изменяя исходную последовательность."""
    primary = _primary_key(key)

    with_value = [recipe for recipe in recipes if primary(recipe) is not None]
    without_value = [recipe for recipe in recipes if primary(recipe) is None]

    # Вторичный ключ применяется первым: сортировка стабильна, поэтому порядок
    # по названию сохранится при равных значениях основного ключа.
    with_value.sort(key=lambda recipe: recipe.title.casefold())
    without_value.sort(key=lambda recipe: recipe.title.casefold())
    with_value.sort(key=primary, reverse=descending)

    return with_value + without_value


__all__ = ["SortKey", "sort_recipes"]
