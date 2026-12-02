"""Точка входа приложения.

Собирает контекст, проверяет режим одного экземпляра и показывает главное окно.
"""

import sys

from PySide6.QtWidgets import QApplication, QMessageBox

from recipelib.ui.bootstrap import build_context
from recipelib.ui.main_window import MainWindow
from recipelib.ui.paths import default_data_directory
from recipelib.ui.single_instance import ALREADY_RUNNING_MESSAGE, SingleInstance


def main() -> int:
    """Запустить приложение; вернуть код выхода."""
    application = QApplication(sys.argv)
    data_directory = default_data_directory()
    data_directory.mkdir(parents=True, exist_ok=True)

    instance = SingleInstance(data_directory / "app.lock")
    if not instance.acquire():
        QMessageBox.warning(None, "Библиотека рецептов", ALREADY_RUNNING_MESSAGE)
        return 1

    context = build_context(data_directory)
    window = MainWindow(context)
    window.show()
    window.check_storage(data_directory)
    window.maybe_restore_draft()
    try:
        return application.exec()
    finally:
        context.close()
        instance.release()


if __name__ == "__main__":
    raise SystemExit(main())
