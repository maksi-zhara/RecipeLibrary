"""Контроллер списка рецептов (FR-04, FR-05, FR-06).

Хранит текущие критерии поиска/фильтра/сортировки и перезаполняет модель
результатами ``RecipeService.search``.
"""

from collections.abc import Sequence

from PySide6.QtCore import QObject

from recipelib.application.recipe_service import RecipeService
from recipelib.domain.sorting import SortKey
from recipelib.ui.recipe_list_model import RecipeListModel


class RecipeListController(QObject):
    """Связывает критерии интерфейса с поиском в сервисе."""

    def __init__(
        self,
        service: RecipeService,
        model: RecipeListModel,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._service = service
        self._model = model
        self._query = ""
        self._categories: tuple[str, ...] = ()
        self._tags: tuple[str, ...] = ()
        self._sort_key = SortKey.ADDED_AT
        self._descending = True

    def refresh(self) -> None:
        """Пересчитать список по текущим критериям."""
        self._model.set_recipes(
            self._service.search(
                query=self._query,
                categories=self._categories,
                tags=self._tags,
                sort_key=self._sort_key,
                descending=self._descending,
            )
        )

    def set_query(self, query: str) -> None:
        """Задать поисковый запрос (FR-04)."""
        self._query = query
        self.refresh()

    def set_categories(self, categories: Sequence[str]) -> None:
        """Задать выбранные категории (FR-05)."""
        self._categories = tuple(categories)
        self.refresh()

    def set_tags(self, tags: Sequence[str]) -> None:
        """Задать выбранные теги (FR-05)."""
        self._tags = tuple(tags)
        self.refresh()

    def set_sort(self, sort_key: SortKey, descending: bool) -> None:
        """Задать ключ и направление сортировки (FR-06)."""
        self._sort_key = sort_key
        self._descending = descending
        self.refresh()
