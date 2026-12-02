"""Точка входа приложения.

Собирает контекст, проверяет режим одного экземпляра и показывает главное окно.
"""

import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication, QMessageBox

from recipelib.ui.bootstrap import build_context
from recipelib.ui.main_window import MainWindow
from recipelib.ui.paths import default_data_directory
from recipelib.ui.single_instance import ALREADY_RUNNING_MESSAGE, SingleInstance


def run(application: QApplication, data_directory: str | Path) -> int:
    """Запустить приложение в заданном каталоге данных; вернуть код выхода."""
    directory = Path(data_directory)
    directory.mkdir(parents=True, exist_ok=True)

    instance = SingleInstance(directory / "app.lock")
    if not instance.acquire():
        QMessageBox.warning(None, "Библиотека рецептов", ALREADY_RUNNING_MESSAGE)
        return 1

    context = build_context(directory)
    window = MainWindow(context)
    window.show()
    window.check_storage(directory)
    window.maybe_restore_draft()
    try:
        return application.exec()
    finally:
        context.close()
        instance.release()


def main() -> int:
    """Точка входа: создать приложение и запустить его."""
    return run(QApplication(sys.argv), default_data_directory())


if __name__ == "__main__":
    raise SystemExit(main())
