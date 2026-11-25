"""Импорт и экспорт рецептов в JSON (FR-11, FR-12).

Формат файла::

    {
      "schema_version": "1.0",
      "recipes": [ { ... }, ... ]
    }

Совпадение основной (major) версии обязательно; неизвестные поля игнорируются.
Фотографии не экспортируются — это файлы, не переносимые между машинами.
"""

import json
from collections.abc import Sequence
from dataclasses import replace
from datetime import datetime
from enum import StrEnum
from typing import Any

from recipelib.domain.normalization import normalize
from recipelib.domain.recipe import DEFAULT_CATEGORY, DEFAULT_SERVINGS, Ingredient, Recipe

SCHEMA_VERSION = "1.0"


class SchemaVersionError(ValueError):
    """Файл содержит отсутствующую, некорректную или несовместимую версию формата."""


class DuplicateStrategy(StrEnum):
    """Поведение при совпадении названия во время импорта."""

    SKIP = "skip"
    UPDATE = "update"
    COPY = "copy"


def export_json(recipes: Sequence[Recipe]) -> str:
    """Сериализовать рецепты в JSON с полем версии формата."""
    payload = {
        "schema_version": SCHEMA_VERSION,
        "recipes": [recipe_to_dict(recipe) for recipe in recipes],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def import_json(text: str) -> list[Recipe]:
    """Разобрать JSON-файл, проверив совместимость основной версии формата."""
    payload = json.loads(text)
    _check_version(payload)
    return [recipe_from_dict(item) for item in payload.get("recipes", [])]


def merge_recipes(
    existing: Sequence[Recipe],
    imported: Sequence[Recipe],
    strategy: DuplicateStrategy = DuplicateStrategy.COPY,
) -> list[Recipe]:
    """Влить импортированные рецепты в коллекцию, разрешив дубликаты названий."""
    result = list(existing)
    known_titles = {normalize(recipe.title) for recipe in result}

    for recipe in imported:
        key = normalize(recipe.title)
        if key not in known_titles:
            result.append(recipe)
            known_titles.add(key)
        elif strategy is DuplicateStrategy.SKIP:
            continue
        elif strategy is DuplicateStrategy.UPDATE:
            index = next(i for i, current in enumerate(result) if normalize(current.title) == key)
            result[index] = recipe
        else:  # DuplicateStrategy.COPY
            copy_title = _unique_copy_title(recipe.title, known_titles)
            result.append(replace(recipe, title=copy_title))
            known_titles.add(normalize(copy_title))

    return result


def _unique_copy_title(title: str, known_titles: set[str]) -> str:
    candidate = f"{title} (копия)"
    counter = 2
    while normalize(candidate) in known_titles:
        candidate = f"{title} (копия {counter})"
        counter += 1
    return candidate


def recipe_to_dict(recipe: Recipe) -> dict[str, Any]:
    return {
        "title": recipe.title,
        "ingredients": [
            {"name": item.name, "amount": item.amount, "unit": item.unit}
            for item in recipe.ingredients
        ],
        "steps": list(recipe.steps),
        "category": recipe.category,
        "tags": list(recipe.tags),
        "cooking_time": recipe.cooking_time,
        "servings": recipe.servings,
        "note": recipe.note,
        "added_at": recipe.added_at.isoformat() if recipe.added_at else None,
    }


def recipe_from_dict(data: dict[str, Any]) -> Recipe:
    added_at = data.get("added_at")
    return Recipe(
        title=data["title"],
        ingredients=[
            Ingredient(
                name=item["name"],
                amount=item.get("amount"),
                unit=item.get("unit", "г"),
            )
            for item in data["ingredients"]
        ],
        steps=list(data["steps"]),
        category=data.get("category", DEFAULT_CATEGORY),
        tags=list(data.get("tags", [])),
        cooking_time=data.get("cooking_time"),
        servings=data.get("servings", DEFAULT_SERVINGS),
        note=data.get("note"),
        added_at=datetime.fromisoformat(added_at) if added_at else None,
    )


def _check_version(payload: Any) -> None:
    version = payload.get("schema_version")
    if not isinstance(version, str):
        raise SchemaVersionError("Файл не содержит поля schema_version")
    major, _, _minor = version.partition(".")
    if not major.isdigit():
        raise SchemaVersionError(f"Некорректная версия формата: {version!r}")
    expected_major = SCHEMA_VERSION.split(".")[0]
    if major != expected_major:
        raise SchemaVersionError(
            f"Несовместимая версия формата: {version} (ожидается {SCHEMA_VERSION})"
        )
