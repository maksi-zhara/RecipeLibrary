"""Сценарии работы с рецептами (FR-01, FR-02, FR-04…FR-09).

Сервис связывает доменные правила (валидация, фильтрация, сортировка) с
хранилищем. Зависит от порта ``RecipeRepository``, а не от SQLite.
"""

from collections.abc import Callable, Sequence
from dataclasses import replace
from datetime import datetime

from recipelib.application.ports import RecipeRepository
from recipelib.domain.filtering import filter_recipes
from recipelib.domain.recipe import Recipe
from recipelib.domain.sorting import SortKey, sort_recipes
from recipelib.domain.validation import ValidationError, validate


class RecipeValidationError(Exception):
    """Рецепт не прошёл проверку; ``errors`` содержит список нарушений."""

    def __init__(self, errors: list[ValidationError]) -> None:
        super().__init__("Рецепт содержит ошибки")
        self.errors = errors


class RecipeService:
    """Сценарии над коллекцией рецептов."""

    def __init__(
        self,
        repository: RecipeRepository,
        clock: Callable[[], datetime] = datetime.now,
    ) -> None:
        self._repository = repository
        self._clock = clock

    def create(self, recipe: Recipe) -> int:
        """Проверить и сохранить новый рецепт; вернуть идентификатор (FR-01/02)."""
        self._ensure_valid(recipe)
        if recipe.added_at is None:
            recipe = replace(recipe, added_at=self._clock())
        return self._repository.add(recipe)

    def update(self, recipe_id: int, recipe: Recipe) -> None:
        """Проверить и заменить рецепт (FR-07)."""
        self._ensure_valid(recipe)
        self._repository.update(recipe_id, recipe)

    def get(self, recipe_id: int) -> Recipe | None:
        """Вернуть рецепт по идентификатору."""
        return self._repository.get(recipe_id)

    def list_all(self) -> list[Recipe]:
        """Все рецепты, без корзины (FR-03)."""
        return self._repository.list_all()

    def favorites(self) -> list[Recipe]:
        """Избранные рецепты (FR-09)."""
        return self._repository.list_favorites()

    def trash(self) -> list[Recipe]:
        """Рецепты в корзине (FR-08)."""
        return self._repository.list_trash()

    def move_to_trash(self, recipe_id: int) -> None:
        """Переместить рецепт в корзину (FR-08)."""
        self._repository.soft_delete(recipe_id)

    def restore(self, recipe_id: int) -> None:
        """Восстановить рецепт из корзины (FR-08)."""
        self._repository.restore(recipe_id)

    def purge(self, recipe_id: int) -> None:
        """Окончательно удалить рецепт (FR-08)."""
        self._repository.delete(recipe_id)

    def set_favorite(self, recipe_id: int, is_favorite: bool) -> None:
        """Отметить/снять «Избранное» (FR-09)."""
        self._repository.set_favorite(recipe_id, is_favorite)

    def search(
        self,
        *,
        query: str = "",
        categories: Sequence[str] = (),
        tags: Sequence[str] = (),
        sort_key: SortKey = SortKey.ADDED_AT,
        descending: bool = True,
    ) -> list[Recipe]:
        """Поиск с фильтрацией и сортировкой (FR-04/05/06)."""
        recipes = self._candidates(query)
        filtered = filter_recipes(recipes, categories=categories, tags=tags)
        return sort_recipes(filtered, key=sort_key, descending=descending)

    def _candidates(self, query: str) -> list[Recipe]:
        if not query.strip():
            return self._repository.list_all()
        ids = self._repository.find_ids_by_text(query)
        found = (self._repository.get(recipe_id) for recipe_id in ids)
        return [recipe for recipe in found if recipe is not None]

    @staticmethod
    def _ensure_valid(recipe: Recipe) -> None:
        errors = validate(recipe)
        if errors:
            raise RecipeValidationError(errors)
