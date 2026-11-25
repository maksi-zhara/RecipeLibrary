"""Контроль объёма хранилища (NFR-03).

Общий объём данных (база и фотографии) ограничен 5 ГБ; при заполнении на 90 %
пользователю выводится предупреждение.
"""

from pathlib import Path

STORAGE_LIMIT_BYTES = 5 * 1024**3
WARN_RATIO = 0.9


def directory_size(directory: str | Path) -> int:
    """Суммарный размер файлов в каталоге (рекурсивно)."""
    path = Path(directory)
    if not path.exists():
        return 0
    return sum(item.stat().st_size for item in path.rglob("*") if item.is_file())


def storage_ratio(data_directory: str | Path, limit_bytes: int = STORAGE_LIMIT_BYTES) -> float:
    """Доля занятого хранилища от лимита."""
    return directory_size(data_directory) / limit_bytes


def should_warn(data_directory: str | Path, limit_bytes: int = STORAGE_LIMIT_BYTES) -> bool:
    """Пора ли предупредить о заполнении хранилища (≥ 90 %)."""
    return storage_ratio(data_directory, limit_bytes) >= WARN_RATIO
