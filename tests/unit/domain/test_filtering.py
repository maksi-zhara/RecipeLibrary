"""Тесты фильтрации рецептов (FR-05).

Решения по неоднозначностям ТЗ:
- несколько категорий — логическое ИЛИ (рецепт любой из выбранных);
- несколько тегов — логическое И (рецепт содержит все выбранные теги);
- фильтры комбинируются с поиском по логическому И;
- сравнение тегов не учитывает регистр и различия «ё»/«е»;
- порядок рецептов сохраняется.
"""

from recipelib.domain.filtering import filter_recipes
from recipelib.domain.recipe import Ingredient, Recipe


def make_recipe(
    title: str,
    *,
    category: str = "Без категории",
    tags: list[str] | None = None,
    ingredients: list[str] | None = None,
) -> Recipe:
    return Recipe(
        title=title,
        ingredients=[Ingredient(name=name, amount=1, unit="г") for name in (ingredients or ["X"])],
        steps=["шаг"],
        category=category,
        tags=tags or [],
    )


def titles(recipes: list[Recipe]) -> list[str]:
    return [recipe.title for recipe in recipes]


def sample() -> list[Recipe]:
    return [
        make_recipe("Борщ", category="Супы", tags=["суп", "свёкла"], ingredients=["Свёкла"]),
        make_recipe("Щи", category="Супы", tags=["суп"], ingredients=["Капуста"]),
        make_recipe("Цезарь", category="Салаты", tags=["салат", "курица"], ingredients=["Курица"]),
        make_recipe("Компот", category="Напитки", tags=["напиток"], ingredients=["Ягоды"]),
    ]


class TestNoFilters:
    def test_empty_filters_keep_everything_in_order(self) -> None:
        recipes = sample()
        assert titles(filter_recipes(recipes)) == titles(recipes)

    def test_empty_input(self) -> None:
        assert filter_recipes([]) == []


class TestCategories:
    def test_single_category(self) -> None:
        assert titles(filter_recipes(sample(), categories=["Салаты"])) == ["Цезарь"]

    def test_multiple_categories_are_combined_with_or(self) -> None:
        result = filter_recipes(sample(), categories=["Салаты", "Напитки"])
        assert set(titles(result)) == {"Цезарь", "Компот"}

    def test_unknown_category_yields_nothing(self) -> None:
        assert filter_recipes(sample(), categories=["Десерты"]) == []


class TestTags:
    def test_single_tag(self) -> None:
        assert set(titles(filter_recipes(sample(), tags=["суп"]))) == {"Борщ", "Щи"}

    def test_multiple_tags_require_all(self) -> None:
        assert titles(filter_recipes(sample(), tags=["суп", "свёкла"])) == ["Борщ"]

    def test_tag_matching_ignores_case_and_yo(self) -> None:
        assert titles(filter_recipes(sample(), tags=["СУП", "СВЕКЛА"])) == ["Борщ"]


class TestQuery:
    def test_matches_title(self) -> None:
        assert titles(filter_recipes(sample(), query="борщ")) == ["Борщ"]

    def test_matches_ingredient(self) -> None:
        assert set(titles(filter_recipes(sample(), query="курица"))) == {"Цезарь"}

    def test_matches_tag(self) -> None:
        assert titles(filter_recipes(sample(), query="напиток")) == ["Компот"]

    def test_query_yo_insensitive(self) -> None:
        assert titles(filter_recipes(sample(), query="свекла")) == ["Борщ"]

    def test_empty_query_keeps_everything(self) -> None:
        assert titles(filter_recipes(sample(), query="")) == titles(sample())

    def test_no_match(self) -> None:
        assert filter_recipes(sample(), query="пицца") == []


class TestCombinations:
    def test_category_and_query(self) -> None:
        result = filter_recipes(sample(), categories=["Супы"], query="капуста")
        assert titles(result) == ["Щи"]

    def test_category_and_tag(self) -> None:
        result = filter_recipes(sample(), categories=["Супы"], tags=["свёкла"])
        assert titles(result) == ["Борщ"]

    def test_all_filters_together(self) -> None:
        result = filter_recipes(sample(), categories=["Супы"], tags=["суп"], query="бор")
        assert titles(result) == ["Борщ"]

    def test_conflicting_filters_yield_nothing(self) -> None:
        result = filter_recipes(sample(), categories=["Напитки"], query="борщ")
        assert result == []
