"""Фильтрация рецептов (FR-05).

Фильтры комбинируются с поиском по логическому И:

- категории — ИЛИ (рецепт относится к любой из выбранных);
- теги — И (рецепт содержит все выбранные теги);
- запрос — подстрочный поиск по названию, ингредиентам и тегам (FR-04).

Сравнение тегов выполняется по правилам нормализации (регистр, «ё»/«е»).
Порядок рецептов сохраняется.
"""

from collections.abc import Sequence

from recipelib.domain.normalization import contains, normalize
from recipelib.domain.recipe import Recipe


def filter_recipes(
    recipes: Sequence[Recipe],
    *,
    categories: Sequence[str] = (),
    tags: Sequence[str] = (),
    query: str = "",
) -> list[Recipe]:
    """Отфильтровать рецепты по категориям, тегам и поисковому запросу."""
    wanted_categories = set(categories)
    wanted_tags = {normalize(tag) for tag in tags}
    return [
        recipe
        for recipe in recipes
        if _matches_categories(recipe, wanted_categories)
        and _matches_tags(recipe, wanted_tags)
        and _matches_query(recipe, query)
    ]


def _matches_categories(recipe: Recipe, wanted: set[str]) -> bool:
    return not wanted or recipe.category in wanted


def _matches_tags(recipe: Recipe, wanted: set[str]) -> bool:
    if not wanted:
        return True
    recipe_tags = {normalize(tag) for tag in recipe.tags}
    return wanted <= recipe_tags


def _matches_query(recipe: Recipe, query: str) -> bool:
    if not query.strip():
        return True
    haystacks = [recipe.title, *recipe.tags, *(ing.name for ing in recipe.ingredients)]
    return any(contains(text, query) for text in haystacks)
