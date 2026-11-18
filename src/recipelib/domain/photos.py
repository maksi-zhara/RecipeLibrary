"""Проверка фотографии рецепта (FR-13).

Поддерживаются JPG и PNG размером не более 5 МБ. Формат определяется по
расширению и по «магическим» байтам файла; они должны совпадать.
"""

from enum import StrEnum
from pathlib import Path

MAX_PHOTO_BYTES = 5 * 1024 * 1024

_JPEG_MAGIC = b"\xff\xd8\xff"
_PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


class ImageFormat(StrEnum):
    """Поддерживаемые форматы изображений."""

    JPEG = "jpeg"
    PNG = "png"


class PhotoError(ValueError):
    """Фотография не соответствует требованиям FR-13."""


_EXTENSION_FORMATS: dict[str, ImageFormat] = {
    ".jpg": ImageFormat.JPEG,
    ".jpeg": ImageFormat.JPEG,
    ".png": ImageFormat.PNG,
}


def detect_image_format(header: bytes) -> ImageFormat | None:
    """Определить формат изображения по сигнатуре (началу файла)."""
    if header.startswith(_JPEG_MAGIC):
        return ImageFormat.JPEG
    if header.startswith(_PNG_MAGIC):
        return ImageFormat.PNG
    return None


def validate_photo(filename: str, size_bytes: int, header: bytes) -> None:
    """Проверить фотографию; при нарушении требований возбуждает ``PhotoError``."""
    if size_bytes <= 0:
        raise PhotoError("Файл пуст или повреждён")
    if size_bytes > MAX_PHOTO_BYTES:
        raise PhotoError("Файл превышает 5 МБ")

    extension = Path(filename).suffix.lower()
    expected = _EXTENSION_FORMATS.get(extension)
    if expected is None:
        raise PhotoError(f"Неподдерживаемый формат файла: {extension or 'без расширения'}")

    detected = detect_image_format(header)
    if detected is None:
        raise PhotoError("Не удалось определить формат изображения")
    if detected is not expected:
        raise PhotoError("Содержимое файла не соответствует расширению")
