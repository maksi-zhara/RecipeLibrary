"""Тесты путей к данным приложения (NFR-02)."""

from pathlib import Path

from recipelib.ui.paths import (
    APP_DIRNAME,
    DB_FILENAME,
    PHOTOS_DIRNAME,
    database_path,
    default_data_directory,
    photos_directory,
)


def test_database_path(tmp_path: Path) -> None:
    assert database_path(tmp_path) == tmp_path / DB_FILENAME


def test_photos_directory(tmp_path: Path) -> None:
    assert photos_directory(tmp_path) == tmp_path / PHOTOS_DIRNAME


def test_default_data_directory_is_named(qapp) -> None:  # type: ignore[no-untyped-def]
    assert default_data_directory().name == APP_DIRNAME
