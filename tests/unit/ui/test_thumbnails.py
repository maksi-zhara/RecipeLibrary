"""Тесты миниатюр и заглушки фотографии (FR-03, FR-13)."""

from pathlib import Path

import pytest
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QPixmap, QStandardItem, QStandardItemModel
from PySide6.QtWidgets import QStyleOptionViewItem

from recipelib.infrastructure.photo_storage import PhotoStorage
from recipelib.ui.recipe_list_model import RecipeRole
from recipelib.ui.thumbnails import (
    THUMBNAIL_SIZE,
    ThumbnailDelegate,
    load_thumbnail,
    placeholder_pixmap,
)


@pytest.fixture
def storage(tmp_path: Path) -> PhotoStorage:
    return PhotoStorage(tmp_path / "photos")


def make_photo(storage: PhotoStorage, name: str = "1.png") -> str:
    storage.directory.mkdir(parents=True, exist_ok=True)
    pixmap = QPixmap(32, 32)
    pixmap.fill(Qt.GlobalColor.red)
    pixmap.save(str(storage.path(name)))
    return name


class TestLoadThumbnail:
    def test_placeholder_without_photo(self, qapp, storage: PhotoStorage) -> None:
        pixmap = load_thumbnail(storage, None)
        assert not pixmap.isNull()
        assert pixmap.size() == QSize(THUMBNAIL_SIZE, THUMBNAIL_SIZE)

    def test_placeholder_when_file_missing(self, qapp, storage: PhotoStorage) -> None:
        assert load_thumbnail(storage, "missing.png").size() == QSize(
            THUMBNAIL_SIZE, THUMBNAIL_SIZE
        )

    def test_loads_existing_photo(self, qapp, storage: PhotoStorage) -> None:
        name = make_photo(storage)
        pixmap = load_thumbnail(storage, name)
        assert not pixmap.isNull()
        assert pixmap.width() <= THUMBNAIL_SIZE

    def test_placeholder_size(self, qapp) -> None:
        assert placeholder_pixmap(10).size() == QSize(10, 10)


class TestDelegate:
    def test_sets_decoration_and_icon(self, qapp, storage: PhotoStorage) -> None:
        model = QStandardItemModel()
        item = QStandardItem("Борщ")
        item.setData(None, RecipeRole.PHOTO_PATH)
        model.appendRow(item)
        delegate = ThumbnailDelegate(storage)
        option = QStyleOptionViewItem()
        delegate.initStyleOption(option, model.index(0, 0))
        assert option.decorationSize == QSize(THUMBNAIL_SIZE, THUMBNAIL_SIZE)
        assert not option.icon.isNull()

    def test_uses_photo_thumbnail(self, qapp, storage: PhotoStorage) -> None:
        name = make_photo(storage)
        model = QStandardItemModel()
        item = QStandardItem("Борщ")
        item.setData(name, RecipeRole.PHOTO_PATH)
        model.appendRow(item)
        delegate = ThumbnailDelegate(storage)
        option = QStyleOptionViewItem()
        delegate.initStyleOption(option, model.index(0, 0))
        assert not option.icon.isNull()
