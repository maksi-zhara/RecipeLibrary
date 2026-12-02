"""Тесты виджета списка рецептов (FR-03…FR-06)."""

from unittest.mock import MagicMock

import pytest

from recipelib.domain.sorting import SortKey
from recipelib.ui.recipe_list_model import RecipeListModel
from recipelib.ui.recipe_list_view import SORT_OPTIONS, RecipeListView


@pytest.fixture
def controller() -> MagicMock:
    return MagicMock()


@pytest.fixture
def model() -> RecipeListModel:
    return RecipeListModel()


@pytest.fixture
def view(controller: MagicMock, model: RecipeListModel, qtbot):  # type: ignore[no-untyped-def]
    widget = RecipeListView(controller, model)
    qtbot.addWidget(widget)
    return widget


def test_list_uses_given_model(view, model) -> None:  # type: ignore[no-untyped-def]
    assert view.list.model() is model


def test_search_triggers_query(view, controller) -> None:  # type: ignore[no-untyped-def]
    view.search.setText("борщ")
    controller.set_query.assert_called_with("борщ")


def test_sort_change_triggers_sort(view, controller) -> None:  # type: ignore[no-untyped-def]
    title_ascending = next(
        i
        for i, (_, key, descending) in enumerate(SORT_OPTIONS)
        if key is SortKey.TITLE and not descending
    )
    view.sort.setCurrentIndex(title_ascending)
    controller.set_sort.assert_called_with(SortKey.TITLE, False)


def test_category_toggle_triggers_filter(view, controller) -> None:  # type: ignore[no-untyped-def]
    view.categories.set_selected(["Супы"])
    controller.set_categories.assert_called_with(["Супы"])


def test_tags_filter_triggers(view, controller) -> None:  # type: ignore[no-untyped-def]
    view.tags_edit.setText("суп, свёкла")
    controller.set_tags.assert_called_with(["суп", "свёкла"])


def test_empty_state_message_shown_when_no_results(view, model) -> None:  # type: ignore[no-untyped-def]
    assert view.empty_label.text() == "Ничего не найдено"
    assert view.empty_label.isHidden() is False


def test_empty_state_message_hidden_with_results(view, model) -> None:  # type: ignore[no-untyped-def]
    from recipelib.domain.recipe import Ingredient, Recipe

    model.set_recipes([Recipe(title="Борщ", ingredients=[Ingredient(name="X")], steps=["ш"])])
    assert view.empty_label.isHidden() is True
