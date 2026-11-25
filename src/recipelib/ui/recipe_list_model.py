"""Модель списка рецептов для ``QListView`` (FR-03).

Модель отдаёт название, категорию, время приготовления и путь к миниатюре.
"""

from collections.abc import Sequence
from enum import IntEnum

from PySide6.QtCore import (
    QAbstractListModel,
    QModelIndex,
    QObject,
    QPersistentModelIndex,
    Qt,
)

from recipelib.domain.recipe import Recipe


class RecipeRole(IntEnum):
    """Пользовательские роли элементов списка."""

    TITLE = int(Qt.ItemDataRole.UserRole) + 1
    CATEGORY = int(Qt.ItemDataRole.UserRole) + 2
    COOKING_TIME = int(Qt.ItemDataRole.UserRole) + 3
    PHOTO_PATH = int(Qt.ItemDataRole.UserRole) + 4
    IS_FAVORITE = int(Qt.ItemDataRole.UserRole) + 5
    RECIPE = int(Qt.ItemDataRole.UserRole) + 6


class RecipeListModel(QAbstractListModel):
    """Список рецептов, отображаемый в представлении."""

    def __init__(self, recipes: Sequence[Recipe] = (), parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._recipes: list[Recipe] = list(recipes)

    def rowCount(self, parent: QModelIndex | QPersistentModelIndex = QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._recipes)

    def data(
        self,
        index: QModelIndex | QPersistentModelIndex,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> object:
        if not index.isValid():
            return None
        recipe = self._recipes[index.row()]
        if role in (Qt.ItemDataRole.DisplayRole, RecipeRole.TITLE):
            return recipe.title
        if role == RecipeRole.CATEGORY:
            return recipe.category
        if role == RecipeRole.COOKING_TIME:
            return recipe.cooking_time
        if role == RecipeRole.PHOTO_PATH:
            return recipe.photo_path
        if role == RecipeRole.IS_FAVORITE:
            return recipe.is_favorite
        if role == RecipeRole.RECIPE:
            return recipe
        return None

    def set_recipes(self, recipes: Sequence[Recipe]) -> None:
        """Заменить содержимое списка."""
        self.beginResetModel()
        self._recipes = list(recipes)
        self.endResetModel()

    def recipe_at(self, row: int) -> Recipe:
        """Рецепт по номеру строки."""
        return self._recipes[row]
