"""Автосохранение и восстановление черновика (FR-07).

Сервис тонкий: политику автосохранения (раз в 30 с и при закрытии) задаёт UI,
а здесь сосредоточено само сохранение/чтение/очистка черновика.
"""

from recipelib.application.ports import DraftRepository
from recipelib.domain.recipe import Recipe


class DraftService:
    """Управляет единственным черновиком."""

    def __init__(self, repository: DraftRepository) -> None:
        self._repository = repository

    def save(self, recipe: Recipe) -> None:
        """Сохранить черновик (автосохранение)."""
        self._repository.save(recipe)

    def load(self) -> Recipe | None:
        """Вернуть сохранённый черновик или ``None``."""
        return self._repository.load()

    def clear(self) -> None:
        """Удалить черновик (после сохранения или отказа от восстановления)."""
        self._repository.clear()

    def has_draft(self) -> bool:
        """Есть ли непустой черновик."""
        return self._repository.load() is not None
