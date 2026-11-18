"""Тесты импорта и экспорта JSON (FR-11, FR-12).

Решения по неоднозначностям ТЗ:
- версия формата — строка ``major.minor``; обязательна только основная (major);
- отсутствующее поле ``schema_version`` трактуется как несовместимый формат;
- неизвестные поля при импорте игнорируются;
- фотографии в JSON не экспортируются (это файлы, не переносимые между
  машинами); поле ``photo_path`` при импорте не читается;
- дубликаты названий определяются без учёта регистра и различий «ё»/«е»;
- при стратегии «копия» к названию добавляется суффикс «(копия)», а при
  повторном совпадении — «(копия 2)», «(копия 3)» и т. д.
"""

import json
from datetime import datetime

import pytest

from recipelib.domain.import_export import (
    SCHEMA_VERSION,
    DuplicateStrategy,
    SchemaVersionError,
    export_json,
    import_json,
    merge_recipes,
)
from recipelib.domain.recipe import Ingredient, Recipe


def make_recipe(title: str, **overrides: object) -> Recipe:
    base: dict[str, object] = {
        "title": title,
        "ingredients": [Ingredient(name="Свёкла", amount=200, unit="г")],
        "steps": ["Нарезать", "Варить"],
        "category": "Супы",
        "tags": ["суп"],
        "cooking_time": 40,
        "servings": 4,
        "note": "классика",
        "added_at": datetime(2024, 1, 1, 12, 0),
    }
    base.update(overrides)
    return Recipe(**base)  # type: ignore[arg-type]


def titles(recipes: list[Recipe]) -> list[str]:
    return [recipe.title for recipe in recipes]


class TestExport:
    def test_contains_schema_version(self) -> None:
        payload = json.loads(export_json([make_recipe("Борщ")]))
        assert payload["schema_version"] == SCHEMA_VERSION

    def test_contains_all_recipes_with_fields(self) -> None:
        payload = json.loads(export_json([make_recipe("Борщ")]))
        recipe = payload["recipes"][0]
        assert recipe["title"] == "Борщ"
        assert recipe["category"] == "Супы"
        assert recipe["tags"] == ["суп"]
        assert recipe["ingredients"][0] == {"name": "Свёкла", "amount": 200.0, "unit": "г"}

    def test_empty_collection(self) -> None:
        payload = json.loads(export_json([]))
        assert payload["recipes"] == []


class TestRoundTrip:
    def test_recipes_survive_round_trip(self) -> None:
        recipes = [make_recipe("Борщ"), make_recipe("Щи", tags=[], cooking_time=None)]
        assert import_json(export_json(recipes)) == recipes

    def test_to_taste_amount_survives(self) -> None:
        recipe = make_recipe("Борщ", ingredients=[Ingredient(name="Соль", amount=None, unit="г")])
        restored = import_json(export_json([recipe]))[0]
        assert restored.ingredients[0].amount is None


class TestVersioning:
    def test_incompatible_major_rejected(self) -> None:
        payload = {"schema_version": "2.0", "recipes": []}
        with pytest.raises(SchemaVersionError, match=r"2\.0"):
            import_json(json.dumps(payload))

    def test_newer_minor_same_major_accepted(self) -> None:
        payload = {"schema_version": "1.5", "recipes": []}
        assert import_json(json.dumps(payload)) == []

    def test_missing_version_rejected(self) -> None:
        with pytest.raises(SchemaVersionError):
            import_json(json.dumps({"recipes": []}))

    def test_malformed_version_rejected(self) -> None:
        with pytest.raises(SchemaVersionError):
            import_json(json.dumps({"schema_version": "мусор", "recipes": []}))


class TestUnknownFields:
    def test_unknown_recipe_fields_ignored(self) -> None:
        payload = {
            "schema_version": SCHEMA_VERSION,
            "recipes": [
                {
                    "title": "Борщ",
                    "ingredients": [{"name": "Свёкла", "amount": 200, "unit": "г", "extra": 1}],
                    "steps": ["шаг"],
                    "mystery": "ignored",
                }
            ],
        }
        recipes = import_json(json.dumps(payload))
        assert titles(recipes) == ["Борщ"]
        assert recipes[0].ingredients[0].name == "Свёкла"


class TestMerge:
    def test_no_duplicates_appends_all(self) -> None:
        existing = [make_recipe("Борщ")]
        merged = merge_recipes(existing, [make_recipe("Щи")])
        assert titles(merged) == ["Борщ", "Щи"]

    def test_skip_keeps_existing(self) -> None:
        existing = [make_recipe("Борщ", note="старое")]
        merged = merge_recipes(
            existing, [make_recipe("Борщ", note="новое")], DuplicateStrategy.SKIP
        )
        assert len(merged) == 1
        assert merged[0].note == "старое"

    def test_update_replaces_existing(self) -> None:
        existing = [make_recipe("Борщ", note="старое")]
        merged = merge_recipes(
            existing, [make_recipe("Борщ", note="новое")], DuplicateStrategy.UPDATE
        )
        assert len(merged) == 1
        assert merged[0].note == "новое"

    def test_copy_appends_with_suffix(self) -> None:
        existing = [make_recipe("Борщ")]
        merged = merge_recipes(existing, [make_recipe("Борщ")], DuplicateStrategy.COPY)
        assert titles(merged) == ["Борщ", "Борщ (копия)"]

    def test_copy_twice_increments_suffix(self) -> None:
        existing = [make_recipe("Борщ"), make_recipe("Борщ (копия)")]
        merged = merge_recipes(existing, [make_recipe("Борщ")], DuplicateStrategy.COPY)
        assert titles(merged) == ["Борщ", "Борщ (копия)", "Борщ (копия 2)"]

    def test_default_strategy_is_copy(self) -> None:
        merged = merge_recipes([make_recipe("Борщ")], [make_recipe("Борщ")])
        assert titles(merged) == ["Борщ", "Борщ (копия)"]

    def test_duplicate_detection_ignores_case_and_yo(self) -> None:
        existing = [make_recipe("Свёкла")]
        merged = merge_recipes(existing, [make_recipe("свекла")], DuplicateStrategy.SKIP)
        assert len(merged) == 1
