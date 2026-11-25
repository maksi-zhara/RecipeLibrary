"""Построение теневого текста для поиска (FR-04).

``build_search_text`` собирает нормализованное представление названия,
ингредиентов и тегов — его хранит колонка ``recipes.search_text``, по которой
выполняется подстрочный поиск.
"""

from recipelib.domain.normalization import normalize
from recipelib.domain.recipe import Recipe


def build_search_text(recipe: Recipe) -> str:
    """Собрать нормализованный поисковый текст рецепта."""
    parts = [recipe.title, *(item.name for item in recipe.ingredients), *recipe.tags]
    return " ".join(normalized for part in parts if (normalized := normalize(part)))
