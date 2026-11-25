"""Пути к данным приложения (NFR-02).

Каталог данных, файл базы SQLite и каталог фотографий выводятся из базового
каталога, что делает функции удобными для тестирования.
"""

from pathlib import Path

from PySide6.QtCore import QStandardPaths

DB_FILENAME = "recipes.sqlite"
PHOTOS_DIRNAME = "photos"
APP_DIRNAME = "RecipeLibrary"


def default_data_directory() -> Path:
    """Каталог данных по умолчанию (``%APPDATA%`` на Windows)."""
    base = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)
    return Path(base) / APP_DIRNAME


def database_path(data_directory: str | Path) -> Path:
    """Путь к файлу базы данных SQLite."""
    return Path(data_directory) / DB_FILENAME


def photos_directory(data_directory: str | Path) -> Path:
    """Путь к каталогу фотографий."""
    return Path(data_directory) / PHOTOS_DIRNAME
