"""Тесты построения поискового текста (FR-04)."""

from recipelib.domain.recipe import Ingredient, Recipe
from recipelib.domain.search_index import build_search_text


def make_recipe(**overrides: object) -> Recipe:
    base: dict[str, object] = {
        "title": "Борщ",
        "ingredients": [Ingredient(name="Свёкла", amount=200, unit="г")],
        "steps": ["шаг"],
        "tags": ["суп"],
    }
    base.update(overrides)
    return Recipe(**base)  # type: ignore[arg-type]


def test_includes_title_ingredients_and_tags() -> None:
    text = build_search_text(make_recipe())
    assert text == "борщ свекла суп"


def test_is_normalized() -> None:
    recipe = make_recipe(title="Сыр-Тофу", ingredients=[Ingredient(name="ФЕТА")], tags=["Закуска"])
    assert build_search_text(recipe) == "сыр тофу фета закуска"


def test_empty_parts_are_skipped() -> None:
    recipe = make_recipe(title="Борщ", ingredients=[Ingredient(name="  ")], tags=[""])
    assert build_search_text(recipe) == "борщ"


def test_title_first_then_ingredients_then_tags() -> None:
    recipe = make_recipe(
        title="A",
        ingredients=[Ingredient(name="B"), Ingredient(name="C")],
        tags=["D", "E"],
    )
    assert build_search_text(recipe) == "a b c d e"
