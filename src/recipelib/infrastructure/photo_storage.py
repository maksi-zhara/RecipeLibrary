"""Файловое хранилище фотографий (FR-13, NFR-02).

Фотографии лежат отдельными файлами в каталоге; в базе хранится только имя
файла. Перед сохранением файл проверяется по правилам ``validate_photo``.
"""

from pathlib import Path

from recipelib.domain.photos import validate_photo

_HEADER_BYTES = 16


class PhotoStorage:
    """Копирует и хранит файлы фотографий в заданном каталоге."""

    def __init__(self, directory: str | Path) -> None:
        self.directory = Path(directory)

    def save(self, source: str | Path, recipe_id: int) -> str:
        """Проверить и скопировать фотографию; вернуть имя файла в хранилище."""
        source_path = Path(source)
        data = source_path.read_bytes()
        validate_photo(source_path.name, size_bytes=len(data), header=data[:_HEADER_BYTES])
        name = f"{recipe_id}{source_path.suffix.lower()}"
        self.directory.mkdir(parents=True, exist_ok=True)
        (self.directory / name).write_bytes(data)
        return name

    def load(self, name: str) -> bytes:
        """Прочитать содержимое фотографии."""
        return (self.directory / name).read_bytes()

    def path(self, name: str) -> Path:
        """Полный путь к файлу фотографии."""
        return self.directory / name

    def exists(self, name: str) -> bool:
        """Есть ли файл фотографии в хранилище."""
        return (self.directory / name).is_file()

    def delete(self, name: str) -> None:
        """Удалить фотографию, если она есть."""
        (self.directory / name).unlink(missing_ok=True)
