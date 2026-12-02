"""Привязка и удаление фотографии рецепта (FR-13).

Файл сохраняется в хранилище, а в рецепте хранится имя файла. Проверка формата
и размера выполняется хранилищем (``validate_photo``).
"""

from dataclasses import replace
from pathlib import Path

from recipelib.application.ports import PhotoStorage, RecipeRepository
from recipelib.domain.recipe import Recipe


class RecipeNotFoundError(LookupError):
    """Рецепт с указанным идентификатором не найден."""


class PhotoService:
    """Связывает рецепт с файлом фотографии."""

    def __init__(self, repository: RecipeRepository, storage: PhotoStorage) -> None:
        self._repository = repository
        self._storage = storage

    @property
    def storage(self) -> PhotoStorage:
        """Файловое хранилище фотографий."""
        return self._storage

    def attach(self, recipe_id: int, source: str | Path) -> str:
        """Проверить, сохранить фотографию и записать её имя в рецепт."""
        recipe = self._require(recipe_id)
        name = self._storage.save(source, recipe_id)
        self._repository.update(recipe_id, replace(recipe, photo_path=name))
        return name

    def remove(self, recipe_id: int) -> None:
        """Удалить файл фотографии и очистить поле рецепта."""
        recipe = self._require(recipe_id)
        if recipe.photo_path is None:
            return
        self._storage.delete(recipe.photo_path)
        self._repository.update(recipe_id, replace(recipe, photo_path=None))

    def _require(self, recipe_id: int) -> Recipe:
        recipe = self._repository.get(recipe_id)
        if recipe is None:
            raise RecipeNotFoundError(f"Рецепт {recipe_id} не найден")
        return recipe
