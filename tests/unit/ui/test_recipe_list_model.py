"""Тесты модели списка рецептов (FR-03)."""

from PySide6.QtCore import QModelIndex, Qt

from recipelib.domain.recipe import Ingredient, Recipe
from recipelib.ui.recipe_list_model import RecipeListModel, RecipeRole


def make_recipe(title: str = "Борщ", **overrides: object) -> Recipe:
    base: dict[str, object] = {
        "title": title,
        "ingredients": [Ingredient(name="Свёкла")],
        "steps": ["шаг"],
        "category": "Супы",
    }
    base.update(overrides)
    return Recipe(**base)  # type: ignore[arg-type]


def test_empty_model_has_no_rows() -> None:
    assert RecipeListModel().rowCount() == 0


def test_row_count_matches_recipes() -> None:
    assert RecipeListModel([make_recipe("A"), make_recipe("B")]).rowCount() == 2


def test_display_role_returns_title() -> None:
    model = RecipeListModel([make_recipe("Борщ")])
    assert model.data(model.index(0), Qt.ItemDataRole.DisplayRole) == "Борщ"


def test_category_role() -> None:
    model = RecipeListModel([make_recipe(category="Салаты")])
    assert model.data(model.index(0), RecipeRole.CATEGORY) == "Салаты"


def test_cooking_time_role() -> None:
    model = RecipeListModel([make_recipe(cooking_time=40)])
    assert model.data(model.index(0), RecipeRole.COOKING_TIME) == 40


def test_cooking_time_role_none_when_absent() -> None:
    model = RecipeListModel([make_recipe()])
    assert model.data(model.index(0), RecipeRole.COOKING_TIME) is None


def test_photo_path_role() -> None:
    model = RecipeListModel([make_recipe(photo_path="1.jpg")])
    assert model.data(model.index(0), RecipeRole.PHOTO_PATH) == "1.jpg"


def test_favorite_role() -> None:
    model = RecipeListModel([make_recipe(is_favorite=True)])
    assert model.data(model.index(0), RecipeRole.IS_FAVORITE) is True


def test_recipe_role_returns_recipe() -> None:
    recipe = make_recipe()
    model = RecipeListModel([recipe])
    assert model.data(model.index(0), RecipeRole.RECIPE) is recipe


def test_invalid_index_returns_none() -> None:
    model = RecipeListModel([make_recipe()])
    assert model.data(QModelIndex()) is None


def test_set_recipes_replaces_rows() -> None:
    model = RecipeListModel([make_recipe("A")])
    model.set_recipes([make_recipe("B"), make_recipe("C")])
    assert model.rowCount() == 2
    assert model.data(model.index(0)) == "B"


def test_recipe_at() -> None:
    recipe = make_recipe("Борщ")
    assert RecipeListModel([recipe]).recipe_at(0) is recipe
