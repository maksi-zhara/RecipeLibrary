"""Тесты сервиса черновика (FR-07)."""

from unittest.mock import MagicMock

from recipelib.application.draft_service import DraftService
from recipelib.domain.recipe import Ingredient, Recipe


def make_recipe() -> Recipe:
    return Recipe(title="Борщ", ingredients=[Ingredient(name="Свёкла")], steps=["шаг"])


class TestDelegation:
    def test_save(self) -> None:
        repository = MagicMock()
        recipe = make_recipe()
        DraftService(repository).save(recipe)
        repository.save.assert_called_once_with(recipe)

    def test_load(self) -> None:
        repository = MagicMock()
        repository.load.return_value = make_recipe()
        assert DraftService(repository).load() is repository.load.return_value

    def test_clear(self) -> None:
        repository = MagicMock()
        DraftService(repository).clear()
        repository.clear.assert_called_once()


class TestHasDraft:
    def test_true_when_present(self) -> None:
        repository = MagicMock()
        repository.load.return_value = make_recipe()
        assert DraftService(repository).has_draft() is True

    def test_false_when_absent(self) -> None:
        repository = MagicMock()
        repository.load.return_value = None
        assert DraftService(repository).has_draft() is False
