"""Тесты контроллера списка рецептов (FR-04/05/06)."""

from unittest.mock import MagicMock

import pytest

from recipelib.domain.sorting import SortKey
from recipelib.ui.recipe_list_controller import RecipeListController
from recipelib.ui.recipe_list_model import RecipeListModel


@pytest.fixture
def service() -> MagicMock:
    return MagicMock()


@pytest.fixture
def model() -> RecipeListModel:
    return RecipeListModel()


@pytest.fixture
def controller(service: MagicMock, model: RecipeListModel) -> RecipeListController:
    return RecipeListController(service, model)


class TestRefresh:
    def test_uses_default_criteria(
        self, controller: RecipeListController, service: MagicMock
    ) -> None:
        controller.refresh()
        service.search.assert_called_once_with(
            query="",
            categories=(),
            tags=(),
            sort_key=SortKey.ADDED_AT,
            descending=True,
        )

    def test_fills_model_with_results(
        self, controller: RecipeListController, service: MagicMock, model: RecipeListModel
    ) -> None:
        service.search.return_value = [MagicMock(), MagicMock()]
        controller.refresh()
        assert model.rowCount() == 2


class TestCriteria:
    def test_set_query_triggers_search(
        self, controller: RecipeListController, service: MagicMock
    ) -> None:
        controller.set_query("борщ")
        assert service.search.call_args.kwargs["query"] == "борщ"

    def test_set_categories(self, controller: RecipeListController, service: MagicMock) -> None:
        controller.set_categories(["Супы", "Салаты"])
        assert service.search.call_args.kwargs["categories"] == ("Супы", "Салаты")

    def test_set_tags(self, controller: RecipeListController, service: MagicMock) -> None:
        controller.set_tags(["суп"])
        assert service.search.call_args.kwargs["tags"] == ("суп",)

    def test_set_sort(self, controller: RecipeListController, service: MagicMock) -> None:
        controller.set_sort(SortKey.TITLE, descending=False)
        kwargs = service.search.call_args.kwargs
        assert kwargs["sort_key"] == SortKey.TITLE
        assert kwargs["descending"] is False

    def test_criteria_are_kept_between_refreshes(
        self, controller: RecipeListController, service: MagicMock
    ) -> None:
        controller.set_query("борщ")
        controller.refresh()
        assert service.search.call_args.kwargs["query"] == "борщ"
