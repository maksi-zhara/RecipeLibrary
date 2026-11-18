"""Тесты пересчёта ингредиентов при изменении числа порций (FR-10).

Решения по неоднозначностям ТЗ:
- округление «до 1 знака» выполняется по правилу «половина вверх»;
- минимумы (1 шт. / 0,1) применяются к результату округления; явный ноль
  остаётся нулём, так как округлять нечего.
"""

import pytest
from hypothesis import given
from hypothesis import strategies as st

from recipelib.domain.recipe import UNITS, Ingredient, Recipe
from recipelib.domain.scaling import scale_ingredient, scale_recipe

NON_PIECE_UNITS = [unit for unit in UNITS if unit != "шт."]


def make_recipe(**overrides: object) -> Recipe:
    base: dict[str, object] = {
        "title": "Борщ",
        "ingredients": [Ingredient(name="Свёкла", amount=200, unit="г")],
        "steps": ["Нарезать овощи"],
        "servings": 4,
    }
    base.update(overrides)
    return Recipe(**base)  # type: ignore[arg-type]


class TestProportionalScaling:
    def test_doubling_servings_doubles_grams(self) -> None:
        ing = Ingredient(name="Свёкла", amount=200, unit="г")
        assert scale_ingredient(ing, base_servings=4, new_servings=8).amount == 400

    def test_halving_servings_halves_grams(self) -> None:
        ing = Ingredient(name="Свёкла", amount=200, unit="г")
        assert scale_ingredient(ing, base_servings=4, new_servings=2).amount == 100

    def test_unit_and_name_preserved(self) -> None:
        ing = Ingredient(name="Молоко", amount=500, unit="мл")
        scaled = scale_ingredient(ing, base_servings=4, new_servings=2)
        assert (scaled.name, scaled.unit) == ("Молоко", "мл")


class TestPieceRounding:
    def test_pieces_round_to_whole(self) -> None:
        ing = Ingredient(name="Яйцо", amount=2, unit="шт.")
        assert scale_ingredient(ing, base_servings=4, new_servings=8).amount == 4

    def test_pieces_have_minimum_of_one(self) -> None:
        ing = Ingredient(name="Яйцо", amount=1, unit="шт.")
        assert scale_ingredient(ing, base_servings=4, new_servings=1).amount == 1

    def test_pieces_rounded_half_up(self) -> None:
        ing = Ingredient(name="Яйцо", amount=3, unit="шт.")
        # 3 * (2 / 4) = 1.5 -> 2
        assert scale_ingredient(ing, base_servings=4, new_servings=2).amount == 2


class TestNonPieceRounding:
    def test_rounded_to_one_decimal_half_up(self) -> None:
        ing = Ingredient(name="Специя", amount=1.25, unit="г")
        # 1.25 * 1 = 1.25 -> 1.3 (половина вверх)
        assert scale_ingredient(ing, base_servings=4, new_servings=4).amount == 1.3

    def test_non_piece_has_minimum_of_one_tenth(self) -> None:
        ing = Ingredient(name="Специя", amount=1, unit="г")
        # 1 * (1 / 100) = 0.01 -> минимум 0.1
        assert scale_ingredient(ing, base_servings=100, new_servings=1).amount == 0.1


class TestUntouchedValues:
    def test_to_taste_is_not_scaled(self) -> None:
        ing = Ingredient(name="Соль", amount=None, unit="г")
        assert scale_ingredient(ing, base_servings=4, new_servings=8).amount is None

    def test_explicit_zero_stays_zero(self) -> None:
        ing = Ingredient(name="Вода", amount=0, unit="мл")
        assert scale_ingredient(ing, base_servings=4, new_servings=8).amount == 0


class TestScaleRecipe:
    def test_servings_updated(self) -> None:
        assert scale_recipe(make_recipe(), new_servings=8).servings == 8

    def test_all_ingredients_scaled(self) -> None:
        recipe = make_recipe(
            ingredients=[
                Ingredient(name="Свёкла", amount=200, unit="г"),
                Ingredient(name="Яйцо", amount=2, unit="шт."),
                Ingredient(name="Соль", amount=None, unit="г"),
            ]
        )
        scaled = scale_recipe(recipe, new_servings=8)
        assert [i.amount for i in scaled.ingredients] == [400, 4, None]

    def test_other_fields_unchanged(self) -> None:
        recipe = make_recipe(tags=["суп"], note="классика")
        scaled = scale_recipe(recipe, new_servings=2)
        assert scaled.title == recipe.title
        assert scaled.steps == recipe.steps
        assert scaled.tags == recipe.tags
        assert scaled.note == recipe.note


class TestProperties:
    @given(
        amount=st.integers(min_value=0, max_value=100_000).map(lambda n: n / 10),
        unit=st.sampled_from(NON_PIECE_UNITS),
        servings=st.integers(min_value=1, max_value=100),
    )
    def test_scaling_to_base_servings_is_identity(
        self, amount: float, unit: str, servings: int
    ) -> None:
        ing = Ingredient(name="X", amount=amount, unit=unit)
        assert scale_ingredient(ing, base_servings=servings, new_servings=servings).amount == amount

    @given(
        new_servings=st.integers(min_value=1, max_value=100),
        unit=st.sampled_from(UNITS),
    )
    def test_amount_is_never_negative(self, new_servings: int, unit: str) -> None:
        ing = Ingredient(name="X", amount=10, unit=unit)
        result = scale_ingredient(ing, base_servings=4, new_servings=new_servings).amount
        assert result is not None
        assert result >= 0

    def test_invalid_base_servings_raises(self) -> None:
        ing = Ingredient(name="X", amount=10, unit="г")
        with pytest.raises(ValueError, match="порц"):
            scale_ingredient(ing, base_servings=0, new_servings=4)
