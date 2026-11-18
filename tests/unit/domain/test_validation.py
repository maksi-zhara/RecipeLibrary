"""Тесты валидации рецепта (FR-02, п.4.1 ТЗ)."""

import pytest

from recipelib.domain.recipe import Ingredient, Recipe
from recipelib.domain.validation import ValidationError, validate


def make_recipe(**overrides: object) -> Recipe:
    base: dict[str, object] = {
        "title": "Борщ",
        "ingredients": [Ingredient(name="Свёкла", amount=200, unit="г")],
        "steps": ["Нарезать овощи"],
    }
    base.update(overrides)
    return Recipe(**base)  # type: ignore[arg-type]


def fields(errors: list[ValidationError]) -> set[str]:
    return {error.field for error in errors}


class TestValidRecipe:
    def test_valid_recipe_has_no_errors(self) -> None:
        assert validate(make_recipe()) == []

    def test_title_at_upper_boundary_is_valid(self) -> None:
        assert validate(make_recipe(title="а" * 100)) == []


class TestTitle:
    def test_empty_title_is_rejected(self) -> None:
        assert "title" in fields(validate(make_recipe(title="")))

    def test_whitespace_only_title_is_rejected(self) -> None:
        assert "title" in fields(validate(make_recipe(title="   ")))

    def test_title_longer_than_100_is_rejected(self) -> None:
        assert "title" in fields(validate(make_recipe(title="а" * 101)))


class TestRequiredLists:
    def test_empty_ingredients_is_rejected(self) -> None:
        assert "ingredients" in fields(validate(make_recipe(ingredients=[])))

    def test_empty_steps_is_rejected(self) -> None:
        assert "steps" in fields(validate(make_recipe(steps=[])))


class TestIngredientRules:
    def test_empty_ingredient_name_is_rejected(self) -> None:
        bad = [Ingredient(name="", amount=1, unit="г")]
        assert "ingredients" in fields(validate(make_recipe(ingredients=bad)))

    def test_negative_amount_is_rejected(self) -> None:
        bad = [Ingredient(name="Соль", amount=-1, unit="г")]
        assert "ingredients" in fields(validate(make_recipe(ingredients=bad)))

    def test_to_taste_amount_is_valid(self) -> None:
        ok = [Ingredient(name="Соль", amount=None, unit="г")]
        assert validate(make_recipe(ingredients=ok)) == []

    def test_unknown_unit_is_rejected(self) -> None:
        bad = [Ingredient(name="Мука", amount=1, unit="щепотка")]
        assert "ingredients" in fields(validate(make_recipe(ingredients=bad)))

    def test_ingredient_name_longer_than_100_is_rejected(self) -> None:
        bad = [Ingredient(name="м" * 101, amount=1, unit="г")]
        assert "ingredients" in fields(validate(make_recipe(ingredients=bad)))


class TestOptionalFields:
    def test_more_than_ten_tags_is_rejected(self) -> None:
        assert "tags" in fields(validate(make_recipe(tags=[f"t{i}" for i in range(11)])))

    def test_ten_tags_is_valid(self) -> None:
        assert validate(make_recipe(tags=[f"t{i}" for i in range(10)])) == []

    @pytest.mark.parametrize("servings", [0, -1, 101])
    def test_servings_out_of_range_is_rejected(self, servings: int) -> None:
        assert "servings" in fields(validate(make_recipe(servings=servings)))

    def test_negative_cooking_time_is_rejected(self) -> None:
        assert "cooking_time" in fields(validate(make_recipe(cooking_time=-1)))

    def test_zero_cooking_time_is_valid(self) -> None:
        assert validate(make_recipe(cooking_time=0)) == []

    def test_note_longer_than_1000_is_rejected(self) -> None:
        assert "note" in fields(validate(make_recipe(note="я" * 1001)))

    def test_unknown_category_is_rejected(self) -> None:
        assert "category" in fields(validate(make_recipe(category="Завтраки")))


class TestMultipleViolations:
    def test_all_violations_reported_at_once(self) -> None:
        broken = make_recipe(
            title="",
            ingredients=[],
            steps=[],
            tags=[f"t{i}" for i in range(11)],
            servings=0,
            cooking_time=-1,
            note="я" * 1001,
        )
        assert fields(validate(broken)) == {
            "title",
            "ingredients",
            "steps",
            "tags",
            "servings",
            "cooking_time",
            "note",
        }
