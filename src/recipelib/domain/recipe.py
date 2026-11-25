"""Модель рецепта и ингредиента (п.4.1 ТЗ).

Чистые данные без поведения хранения: слой domain не знает про UI и БД.
"""

from dataclasses import dataclass, field
from datetime import datetime

DEFAULT_CATEGORY = "Без категории"
DEFAULT_SERVINGS = 4

CATEGORIES: tuple[str, ...] = ("Супы", "Салаты", "Десерты", "Напитки", DEFAULT_CATEGORY)
UNITS: tuple[str, ...] = ("г", "кг", "мл", "л", "шт.", "ст. л.", "ч. л.")


@dataclass
class Ingredient:
    """Компонент блюда: название, количество и единица измерения.

    ``amount is None`` означает значение «по вкусу».
    """

    name: str
    amount: float | None = None
    unit: str = "г"


@dataclass
class Recipe:
    """Запись о блюде (п.4.1)."""

    title: str
    ingredients: list[Ingredient]
    steps: list[str]
    category: str = DEFAULT_CATEGORY
    tags: list[str] = field(default_factory=list)
    cooking_time: int | None = None
    servings: int = DEFAULT_SERVINGS
    photo_path: str | None = None
    note: str | None = None
    added_at: datetime | None = None
    is_favorite: bool = False
    is_deleted: bool = False
    id: int | None = None
