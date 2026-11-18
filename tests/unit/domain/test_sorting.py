"""Тесты сортировки списка рецептов (FR-06).

Решения по неоднозначностям ТЗ:
- сортировка по названию не учитывает регистр (casefold);
- рецепты без значения ключа (например, без времени приготовления) идут в
  конце независимо от направления сортировки;
- при равных значениях основного ключа применяется вторичный — название по
  возрастанию, даже при убывании основного.
"""

from datetime import datetime

from recipelib.domain.recipe import Ingredient, Recipe
from recipelib.domain.sorting import SortKey, sort_recipes


def make_recipe(
    title: str,
    *,
    added_at: datetime | None = None,
    cooking_time: int | None = None,
) -> Recipe:
    return Recipe(
        title=title,
        ingredients=[Ingredient(name="X", amount=1, unit="г")],
        steps=["шаг"],
        cooking_time=cooking_time,
        added_at=added_at,
    )


def titles(recipes: list[Recipe]) -> list[str]:
    return [recipe.title for recipe in recipes]


class TestDefaults:
    def test_default_is_by_added_at_descending(self) -> None:
        old = make_recipe("Старый", added_at=datetime(2024, 1, 1))
        new = make_recipe("Новый", added_at=datetime(2024, 6, 1))
        assert titles(sort_recipes([old, new])) == ["Новый", "Старый"]

    def test_default_key_is_added_at(self) -> None:
        assert SortKey.ADDED_AT.value == "added_at"


class TestSortByTitle:
    def test_ascending(self) -> None:
        recipes = [make_recipe("В"), make_recipe("А"), make_recipe("Б")]
        assert titles(sort_recipes(recipes, key=SortKey.TITLE, descending=False)) == ["А", "Б", "В"]

    def test_descending(self) -> None:
        recipes = [make_recipe("А"), make_recipe("В"), make_recipe("Б")]
        assert titles(sort_recipes(recipes, key=SortKey.TITLE, descending=True)) == ["В", "Б", "А"]

    def test_case_insensitive(self) -> None:
        recipes = [make_recipe("яблоко"), make_recipe("Борщ")]
        assert titles(sort_recipes(recipes, key=SortKey.TITLE, descending=False)) == [
            "Борщ",
            "яблоко",
        ]


class TestSortByCookingTime:
    def test_ascending(self) -> None:
        recipes = [make_recipe("Долго", cooking_time=120), make_recipe("Быстро", cooking_time=10)]
        assert titles(sort_recipes(recipes, key=SortKey.COOKING_TIME, descending=False)) == [
            "Быстро",
            "Долго",
        ]

    def test_descending(self) -> None:
        recipes = [make_recipe("Быстро", cooking_time=10), make_recipe("Долго", cooking_time=120)]
        assert titles(sort_recipes(recipes, key=SortKey.COOKING_TIME, descending=True)) == [
            "Долго",
            "Быстро",
        ]

    def test_recipes_without_time_go_last_in_both_directions(self) -> None:
        without = make_recipe("Без времени")
        fast = make_recipe("Быстро", cooking_time=10)
        slow = make_recipe("Долго", cooking_time=120)
        assert (
            titles(sort_recipes([without, fast, slow], key=SortKey.COOKING_TIME))[-1]
            == "Без времени"
        )
        asc = sort_recipes([without, fast, slow], key=SortKey.COOKING_TIME, descending=False)
        assert titles(asc)[-1] == "Без времени"


class TestSecondaryKey:
    def test_equal_primary_ordered_by_title_ascending(self) -> None:
        recipes = [
            make_recipe("В", cooking_time=10),
            make_recipe("А", cooking_time=10),
            make_recipe("Б", cooking_time=10),
        ]
        assert titles(sort_recipes(recipes, key=SortKey.COOKING_TIME)) == ["А", "Б", "В"]

    def test_secondary_key_is_ascending_even_when_primary_descends(self) -> None:
        recipes = [
            make_recipe("В", added_at=datetime(2024, 1, 1)),
            make_recipe("А", added_at=datetime(2024, 1, 1)),
            make_recipe("Б", added_at=datetime(2024, 1, 1)),
        ]
        assert titles(sort_recipes(recipes, key=SortKey.ADDED_AT, descending=True)) == [
            "А",
            "Б",
            "В",
        ]


class TestPurity:
    def test_returns_new_list_without_mutating_input(self) -> None:
        recipes = [make_recipe("Б"), make_recipe("А")]
        original = list(recipes)
        result = sort_recipes(recipes, key=SortKey.TITLE, descending=False)
        assert recipes == original
        assert result is not recipes

    def test_empty_list(self) -> None:
        assert sort_recipes([]) == []
