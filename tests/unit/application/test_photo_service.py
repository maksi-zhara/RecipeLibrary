"""Тесты сервиса фотографий (FR-13)."""

from unittest.mock import MagicMock

import pytest

from recipelib.application.photo_service import PhotoService, RecipeNotFoundError
from recipelib.domain.photos import PhotoError
from recipelib.domain.recipe import Ingredient, Recipe


def make_recipe(photo_path: str | None = None) -> Recipe:
    return Recipe(
        id=1,
        title="Борщ",
        ingredients=[Ingredient(name="Свёкла")],
        steps=["шаг"],
        photo_path=photo_path,
    )


@pytest.fixture
def repository() -> MagicMock:
    return MagicMock()


@pytest.fixture
def storage() -> MagicMock:
    return MagicMock()


class TestAttach:
    def test_saves_and_stores_name(self, repository: MagicMock, storage: MagicMock) -> None:
        repository.get.return_value = make_recipe()
        storage.save.return_value = "1.jpg"
        name = PhotoService(repository, storage).attach(1, "/tmp/photo.jpg")
        assert name == "1.jpg"
        updated = repository.update.call_args.args[1]
        assert updated.photo_path == "1.jpg"

    def test_missing_recipe_raises(self, repository: MagicMock, storage: MagicMock) -> None:
        repository.get.return_value = None
        with pytest.raises(RecipeNotFoundError):
            PhotoService(repository, storage).attach(1, "/tmp/photo.jpg")
        storage.save.assert_not_called()

    def test_invalid_photo_is_not_stored(self, repository: MagicMock, storage: MagicMock) -> None:
        repository.get.return_value = make_recipe()
        storage.save.side_effect = PhotoError("слишком большой файл")
        with pytest.raises(PhotoError):
            PhotoService(repository, storage).attach(1, "/tmp/photo.jpg")
        repository.update.assert_not_called()


class TestRemove:
    def test_deletes_file_and_clears_field(self, repository: MagicMock, storage: MagicMock) -> None:
        repository.get.return_value = make_recipe(photo_path="1.jpg")
        PhotoService(repository, storage).remove(1)
        storage.delete.assert_called_once_with("1.jpg")
        assert repository.update.call_args.args[1].photo_path is None

    def test_noop_when_no_photo(self, repository: MagicMock, storage: MagicMock) -> None:
        repository.get.return_value = make_recipe(photo_path=None)
        PhotoService(repository, storage).remove(1)
        storage.delete.assert_not_called()
        repository.update.assert_not_called()

    def test_missing_recipe_raises(self, repository: MagicMock, storage: MagicMock) -> None:
        repository.get.return_value = None
        with pytest.raises(RecipeNotFoundError):
            PhotoService(repository, storage).remove(1)
