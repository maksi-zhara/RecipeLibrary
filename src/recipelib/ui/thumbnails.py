"""Миниатюры фотографий для списка рецептов (FR-03, FR-13).

Если фотографии нет или файл недоступен, показывается изображение-заглушка.
"""

from PySide6.QtCore import QObject, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import QStyledItemDelegate, QStyleOptionViewItem

from recipelib.application.ports import PhotoStorage
from recipelib.ui.recipe_list_model import RecipeRole

THUMBNAIL_SIZE = 64
PLACEHOLDER_COLOR = QColor(200, 200, 200)


def placeholder_pixmap(size: int = THUMBNAIL_SIZE) -> QPixmap:
    """Изображение-заглушка для рецепта без фотографии."""
    pixmap = QPixmap(size, size)
    pixmap.fill(PLACEHOLDER_COLOR)
    return pixmap


def load_thumbnail(storage: PhotoStorage, name: str | None, size: int = THUMBNAIL_SIZE) -> QPixmap:
    """Загрузить миниатюру фотографии или вернуть заглушку."""
    if name and storage.exists(name):
        pixmap = QPixmap(str(storage.path(name)))
        if not pixmap.isNull():
            return pixmap.scaled(
                size,
                size,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
    return placeholder_pixmap(size)


class ThumbnailDelegate(QStyledItemDelegate):
    """Делегат списка, показывающий миниатюру или заглушку."""

    def __init__(
        self,
        storage: PhotoStorage,
        size: int = THUMBNAIL_SIZE,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._storage = storage
        self._size = size

    def initStyleOption(self, option: QStyleOptionViewItem, index) -> None:  # type: ignore[no-untyped-def]
        super().initStyleOption(option, index)
        name = index.data(RecipeRole.PHOTO_PATH)
        option.icon = QIcon(load_thumbnail(self._storage, name, self._size))
        option.features |= QStyleOptionViewItem.ViewItemFeature.HasDecoration
        option.decorationSize = QSize(self._size, self._size)
