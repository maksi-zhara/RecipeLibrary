"""Тесты проверки фотографии рецепта (FR-13).

Проверяются расширение, фактический формат (по сигнатуре) и размер файла.
Решения по неоднозначностям ТЗ:
- поддерживаются расширения .jpg, .jpeg, .png (регистр не важен);
- фактический формат определяется по «магическим» байтам и должен совпадать
  с расширением;
- пустой файл считается некорректным изображением.
"""

import pytest

from recipelib.domain.photos import (
    MAX_PHOTO_BYTES,
    ImageFormat,
    PhotoError,
    detect_image_format,
    validate_photo,
)

JPEG = b"\xff\xd8\xff\xe0" + b"rest"
PNG = b"\x89PNG\r\n\x1a\n" + b"rest"
GARBAGE = b"not an image"


class TestDetectFormat:
    def test_jpeg(self) -> None:
        assert detect_image_format(JPEG) is ImageFormat.JPEG

    def test_png(self) -> None:
        assert detect_image_format(PNG) is ImageFormat.PNG

    def test_garbage(self) -> None:
        assert detect_image_format(GARBAGE) is None

    def test_empty(self) -> None:
        assert detect_image_format(b"") is None


class TestValidateAccepts:
    def test_valid_jpeg(self) -> None:
        validate_photo("photo.jpg", size_bytes=1024, header=JPEG)

    def test_valid_png(self) -> None:
        validate_photo("photo.png", size_bytes=1024, header=PNG)

    def test_uppercase_extension(self) -> None:
        validate_photo("PHOTO.JPG", size_bytes=1024, header=JPEG)

    def test_jpeg_extension(self) -> None:
        validate_photo("photo.jpeg", size_bytes=1024, header=JPEG)

    def test_exact_max_size_allowed(self) -> None:
        validate_photo("photo.jpg", size_bytes=MAX_PHOTO_BYTES, header=JPEG)


class TestValidateRejects:
    def test_unsupported_extension(self) -> None:
        with pytest.raises(PhotoError, match="формат"):
            validate_photo("photo.gif", size_bytes=1024, header=GARBAGE)

    def test_missing_extension(self) -> None:
        with pytest.raises(PhotoError):
            validate_photo("photo", size_bytes=1024, header=JPEG)

    def test_too_large(self) -> None:
        with pytest.raises(PhotoError, match="5"):
            validate_photo("photo.jpg", size_bytes=MAX_PHOTO_BYTES + 1, header=JPEG)

    def test_empty_file(self) -> None:
        with pytest.raises(PhotoError):
            validate_photo("photo.jpg", size_bytes=0, header=JPEG)

    def test_content_does_not_match_extension(self) -> None:
        with pytest.raises(PhotoError):
            validate_photo("photo.jpg", size_bytes=1024, header=PNG)

    def test_unrecognized_content(self) -> None:
        with pytest.raises(PhotoError):
            validate_photo("photo.jpg", size_bytes=1024, header=GARBAGE)
