"""Пересчёт ингредиентов при изменении числа порций (FR-10).

Количество масштабируется пропорционально отношению нового числа порций к
базовому. Правила округления:

- для «шт.» — до целого, минимум 1 шт.;
- для остальных единиц — до одного знака, минимум 0,1;
- «по вкусу» (``amount is None``) не пересчитывается;
- явный ноль остаётся нулём.
"""

import math
from dataclasses import replace

from recipelib.domain.recipe import Ingredient, Recipe

PIECE_UNIT = "шт."
MIN_PIECE = 1
MIN_OTHER = 0.1
OTHER_DECIMALS = 1


def scale_ingredient(ingredient: Ingredient, base_servings: int, new_servings: int) -> Ingredient:
    """Пересчитать количество ингредиента с ``base_servings`` на ``new_servings``."""
    if base_servings < 1:
        raise ValueError("Базовое число порций должно быть не меньше 1")
    if ingredient.amount is None:
        return replace(ingredient)
    scaled = ingredient.amount * new_servings / base_servings
    if scaled == 0:
        return replace(ingredient, amount=0)
    if ingredient.unit == PIECE_UNIT:
        return replace(ingredient, amount=max(MIN_PIECE, _round_half_up(scaled)))
    return replace(ingredient, amount=max(MIN_OTHER, _round_half_up(scaled, OTHER_DECIMALS)))


def scale_recipe(recipe: Recipe, new_servings: int) -> Recipe:
    """Вернуть копию рецепта с пересчитанными ингредиентами и новым числом порций."""
    ingredients = [
        scale_ingredient(ingredient, recipe.servings, new_servings)
        for ingredient in recipe.ingredients
    ]
    return replace(recipe, ingredients=ingredients, servings=new_servings)


def _round_half_up(value: float, decimals: int = 0) -> float:
    """Округлить по правилу «половина вверх» (в отличие от банковского округления)."""
    factor = float(10**decimals)
    return float(math.floor(value * factor + 0.5)) / factor
