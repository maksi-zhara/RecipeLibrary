"""Тесты модели рецепта и ингредиента (п.4.1 ТЗ)."""

from recipelib.domain.recipe import (
    CATEGORIES,
    DEFAULT_CATEGORY,
    DEFAULT_SERVINGS,
    UNITS,
    Ingredient,
    Recipe,
)


def make_recipe(**overrides: object) -> Recipe:
    """Собрать валидный рецепт, переопределив отдельные поля."""
    base: dict[str, object] = {
        "title": "Борщ",
        "ingredients": [Ingredient(name="Свёкла", amount=200, unit="г")],
        "steps": ["Нарезать овощи", "Варить 40 минут"],
    }
    base.update(overrides)
    return Recipe(**base)  # type: ignore[arg-type]


class TestReferenceLists:
    def test_units_are_metric_from_spec(self) -> None:
        assert set(UNITS) == {"г", "кг", "мл", "л", "шт.", "ст. л.", "ч. л."}

    def test_default_category_is_in_categories(self) -> None:
        assert DEFAULT_CATEGORY == "Без категории"
        assert DEFAULT_CATEGORY in CATEGORIES

    def test_spec_categories_present(self) -> None:
        assert {"Супы", "Салаты", "Десерты", "Напитки"} <= set(CATEGORIES)


class TestIngredient:
    def test_amount_none_means_to_taste(self) -> None:
        assert Ingredient(name="Соль").amount is None

    def test_default_unit_is_grams(self) -> None:
        assert Ingredient(name="Соль").unit == "г"


class TestRecipeDefaults:
    def test_category_defaults(self) -> None:
        assert make_recipe().category == DEFAULT_CATEGORY

    def test_servings_defaults_to_four(self) -> None:
        assert make_recipe().servings == DEFAULT_SERVINGS == 4

    def test_optional_fields_default_to_empty(self) -> None:
        recipe = make_recipe()
        assert recipe.tags == []
        assert recipe.cooking_time is None
        assert recipe.photo_path is None
        assert recipe.note is None
