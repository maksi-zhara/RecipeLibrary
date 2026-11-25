"""Тесты главного окна."""

from unittest.mock import MagicMock

import pytest

from recipelib.domain.recipe import Ingredient, Recipe
from recipelib.ui.main_window import WINDOW_TITLE, MainWindow


def make_recipe(title: str = "Борщ") -> Recipe:
    return Recipe(title=title, ingredients=[Ingredient(name="Свёкла")], steps=["шаг"])


@pytest.fixture
def context() -> MagicMock:
    return MagicMock()


@pytest.fixture
def window(context: MagicMock, qtbot):  # type: ignore[no-untyped-def]
    widget = MainWindow(context)
    qtbot.addWidget(widget)
    return widget


def test_window_title(window) -> None:  # type: ignore[no-untyped-def]
    assert window.windowTitle() == WINDOW_TITLE


def test_central_widget_is_list_view(window) -> None:  # type: ignore[no-untyped-def]
    assert window.centralWidget() is window.view


def test_model_filled_on_start(context: MagicMock, qtbot) -> None:  # type: ignore[no-untyped-def]
    context.recipes.search.return_value = [make_recipe("Борщ"), make_recipe("Щи")]
    window = MainWindow(context)
    qtbot.addWidget(window)
    assert window.model.rowCount() == 2
