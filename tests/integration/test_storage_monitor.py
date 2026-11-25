"""Тесты контроля объёма хранилища (NFR-03)."""

from pathlib import Path

from recipelib.infrastructure.storage_monitor import (
    STORAGE_LIMIT_BYTES,
    directory_size,
    should_warn,
    storage_ratio,
)


def write(path: Path, size: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x" * size)


def test_missing_directory_is_empty(tmp_path: Path) -> None:
    assert directory_size(tmp_path / "nope") == 0


def test_size_sums_files_recursively(tmp_path: Path) -> None:
    write(tmp_path / "a.db", 100)
    write(tmp_path / "photos" / "b.jpg", 50)
    assert directory_size(tmp_path) == 150


def test_ratio(tmp_path: Path) -> None:
    write(tmp_path / "a.db", 90)
    assert storage_ratio(tmp_path, limit_bytes=100) == 0.9


def test_warns_at_ninety_percent(tmp_path: Path) -> None:
    write(tmp_path / "a.db", 90)
    assert should_warn(tmp_path, limit_bytes=100) is True


def test_does_not_warn_below_threshold(tmp_path: Path) -> None:
    write(tmp_path / "a.db", 89)
    assert should_warn(tmp_path, limit_bytes=100) is False


def test_default_limit_is_five_gigabytes() -> None:
    assert STORAGE_LIMIT_BYTES == 5 * 1024**3
