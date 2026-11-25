"""Режим одного экземпляра приложения (п.3 ТЗ).

Повторный запуск не должен создавать второй экземпляр: используется файловая
блокировка ``QLockFile``.
"""

from pathlib import Path

from PySide6.QtCore import QLockFile

ALREADY_RUNNING_MESSAGE = "Приложение уже запущено"


class SingleInstance:
    """Захватывает блокировку, чтобы приложение работало в одном экземпляре."""

    def __init__(self, lock_path: str | Path) -> None:
        self._lock = QLockFile(str(lock_path))

    def acquire(self) -> bool:
        """Попытаться захватить блокировку; ``False`` — приложение уже запущено."""
        return self._lock.tryLock(0)

    def release(self) -> None:
        """Освободить блокировку."""
        self._lock.unlock()
