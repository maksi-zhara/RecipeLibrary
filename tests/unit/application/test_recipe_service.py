"""Тесты сценариев работы с рецептами.

Репозиторий подменяется моком: тесты проверяют, что сервис валидирует данные,
применяет правила domain и вызывает нужные методы хранилища.
"""

from datetime import datetime
from unittest.mock import MagicMock

import pytest

from recipelib.application.recipe_service import RecipeService, RecipeValidationError
from recipelib.domain.recipe import Ingredient, Recipe
from recipelib.domain.sorting import SortKey

FIXED_NOW = datetime(2024, 6, 1, 9, 0)


def make_recipe(title: str = "Борщ", **overrides: object) -> Recipe:
    base: dict[str, object] = {
        "title": title,
        "ingredients": [Ingredient(name="Свёкла", amount=200, unit="г")],
        "steps": ["Нарезать"],
        "category": "Супы",
    }
    base.update(overrides)
    return Recipe(**base)  # type: ignore[arg-type]


@pytest.fixture
def repository() -> MagicMock:
    return MagicMock()


@pytest.fixture
def service(repository: MagicMock) -> RecipeService:
    return RecipeService(repository, clock=lambda: FIXED_NOW)


class TestCreate:
    def test_returns_id(self, service: RecipeService, repository: MagicMock) -> None:
        repository.add.return_value = 42
        assert service.create(make_recipe()) == 42

    def test_stamps_added_at_from_clock(
        self, service: RecipeService, repository: MagicMock
    ) -> None:
        service.create(make_recipe())
        stored = repository.add.call_args.args[0]
        assert stored.added_at == FIXED_NOW

    def test_keeps_existing_added_at(self, service: RecipeService, repository: MagicMock) -> None:
        when = datetime(2020, 1, 1)
        service.create(make_recipe(added_at=when))
        assert repository.add.call_args.args[0].added_at == when

    def test_invalid_recipe_is_rejected(
        self, service: RecipeService, repository: MagicMock
    ) -> None:
        with pytest.raises(RecipeValidationError) as excinfo:
            service.create(make_recipe(title=""))
        assert {error.field for error in excinfo.value.errors} == {"title"}

    def test_invalid_recipe_is_not_stored(
        self, service: RecipeService, repository: MagicMock
    ) -> None:
        with pytest.raises(RecipeValidationError):
            service.create(make_recipe(steps=[]))
        repository.add.assert_not_called()


class TestUpdate:
    def test_valid_update_is_delegated(self, service: RecipeService, repository: MagicMock) -> None:
        service.update(7, make_recipe())
        repository.update.assert_called_once()
        assert repository.update.call_args.args[0] == 7

    def test_invalid_update_is_rejected(
        self, service: RecipeService, repository: MagicMock
    ) -> None:
        with pytest.raises(RecipeValidationError):
            service.update(7, make_recipe(ingredients=[]))
        repository.update.assert_not_called()


class TestDelegation:
    def test_get(self, service: RecipeService, repository: MagicMock) -> None:
        repository.get.return_value = make_recipe()
        assert service.get(1) is repository.get.return_value

    def test_list_all(self, service: RecipeService, repository: MagicMock) -> None:
        repository.list_all.return_value = [make_recipe()]
        assert service.list_all() == repository.list_all.return_value

    def test_favorites(self, service: RecipeService, repository: MagicMock) -> None:
        service.favorites()
        repository.list_favorites.assert_called_once()

    def test_trash(self, service: RecipeService, repository: MagicMock) -> None:
        service.trash()
        repository.list_trash.assert_called_once()

    def test_move_to_trash(self, service: RecipeService, repository: MagicMock) -> None:
        service.move_to_trash(3)
        repository.soft_delete.assert_called_once_with(3)

    def test_restore(self, service: RecipeService, repository: MagicMock) -> None:
        service.restore(3)
        repository.restore.assert_called_once_with(3)

    def test_purge(self, service: RecipeService, repository: MagicMock) -> None:
        service.purge(3)
        repository.delete.assert_called_once_with(3)

    def test_set_favorite(self, service: RecipeService, repository: MagicMock) -> None:
        service.set_favorite(3, True)
        repository.set_favorite.assert_called_once_with(3, True)


class TestSearch:
    def test_empty_query_uses_list_all(self, service: RecipeService, repository: MagicMock) -> None:
        repository.list_all.return_value = [make_recipe()]
        service.search()
        repository.list_all.assert_called_once()
        repository.find_ids_by_text.assert_not_called()

    def test_query_uses_text_index(self, service: RecipeService, repository: MagicMock) -> None:
        recipe = make_recipe()
        repository.find_ids_by_text.return_value = [1]
        repository.get.return_value = recipe
        assert service.search(query="борщ") == [recipe]
        repository.find_ids_by_text.assert_called_once_with("борщ")

    def test_missing_recipes_are_skipped(
        self, service: RecipeService, repository: MagicMock
    ) -> None:
        repository.find_ids_by_text.return_value = [1, 2]
        repository.get.side_effect = [make_recipe(), None]
        assert len(service.search(query="x")) == 1

    def test_category_filter_is_applied(
        self, service: RecipeService, repository: MagicMock
    ) -> None:
        soup = make_recipe("Борщ", category="Супы")
        salad = make_recipe("Цезарь", category="Салаты")
        repository.list_all.return_value = [soup, salad]
        assert service.search(categories=["Супы"]) == [soup]

    def test_tag_filter_is_applied(self, service: RecipeService, repository: MagicMock) -> None:
        tagged = make_recipe("Борщ", tags=["суп"])
        plain = make_recipe("Щи")
        repository.list_all.return_value = [tagged, plain]
        assert service.search(tags=["суп"]) == [tagged]

    def test_sorting_is_applied(self, service: RecipeService, repository: MagicMock) -> None:
        repository.list_all.return_value = [make_recipe("Яблоко"), make_recipe("Борщ")]
        result = service.search(sort_key=SortKey.TITLE, descending=False)
        assert [recipe.title for recipe in result] == ["Борщ", "Яблоко"]
