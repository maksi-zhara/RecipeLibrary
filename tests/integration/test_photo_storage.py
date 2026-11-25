"""Тесты файлового хранилища фотографий (FR-13, NFR-02).

Используется pytest ``tmp_path``: файлы создаются в изолированном временном
каталоге, внешнего состояния нет.
"""

from pathlib import Path

import pytest

from recipelib.domain.photos import MAX_PHOTO_BYTES, PhotoError
from recipelib.infrastructure.photo_storage import PhotoStorage

pytestmark = pytest.mark.integration

JPEG = b"\xff\xd8\xff\xe0" + b"data"
PNG = b"\x89PNG\r\n\x1a\n" + b"data"


@pytest.fixture
def storage(tmp_path: Path) -> PhotoStorage:
    return PhotoStorage(tmp_path / "photos")


def write(tmp_path: Path, name: str, data: bytes) -> Path:
    path = tmp_path / name
    path.write_bytes(data)
    return path


class TestSave:
    def test_returns_name_from_id_and_extension(
        self, storage: PhotoStorage, tmp_path: Path
    ) -> None:
        source = write(tmp_path, "photo.JPG", JPEG)
        assert storage.save(source, recipe_id=5) == "5.jpg"

    def test_copies_file_content(self, storage: PhotoStorage, tmp_path: Path) -> None:
        source = write(tmp_path, "photo.png", PNG)
        name = storage.save(source, recipe_id=1)
        assert storage.load(name) == PNG

    def test_creates_target_directory(self, storage: PhotoStorage, tmp_path: Path) -> None:
        storage.save(write(tmp_path, "photo.jpg", JPEG), recipe_id=1)
        assert storage.directory.is_dir()

    def test_rejects_invalid_photo(self, storage: PhotoStorage, tmp_path: Path) -> None:
        source = write(tmp_path, "photo.jpg", b"not an image")
        with pytest.raises(PhotoError):
            storage.save(source, recipe_id=1)
        assert not storage.exists("1.jpg")

    def test_rejects_too_large(self, storage: PhotoStorage, tmp_path: Path) -> None:
        source = write(tmp_path, "photo.jpg", JPEG + b"x" * MAX_PHOTO_BYTES)
        with pytest.raises(PhotoError):
            storage.save(source, recipe_id=1)


class TestManage:
    def test_exists(self, storage: PhotoStorage, tmp_path: Path) -> None:
        name = storage.save(write(tmp_path, "photo.jpg", JPEG), recipe_id=1)
        assert storage.exists(name) is True
        assert storage.exists("missing.jpg") is False

    def test_path_points_into_directory(self, storage: PhotoStorage) -> None:
        assert storage.path("1.jpg") == storage.directory / "1.jpg"

    def test_delete_removes_file(self, storage: PhotoStorage, tmp_path: Path) -> None:
        name = storage.save(write(tmp_path, "photo.jpg", JPEG), recipe_id=1)
        storage.delete(name)
        assert storage.exists(name) is False

    def test_delete_missing_is_noop(self, storage: PhotoStorage) -> None:
        storage.delete("missing.jpg")
