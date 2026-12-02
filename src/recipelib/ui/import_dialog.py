"""Диалог выбора стратегии при импорте дубликатов (FR-11).

По умолчанию выбирается «Сохранить копию».
"""

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from recipelib.domain.import_export import DuplicateStrategy

STRATEGY_OPTIONS: tuple[tuple[str, DuplicateStrategy], ...] = (
    ("Сохранить копию", DuplicateStrategy.COPY),
    ("Обновить существующий", DuplicateStrategy.UPDATE),
    ("Пропустить", DuplicateStrategy.SKIP),
)


class ImportStrategyDialog(QDialog):
    """Спрашивает, что делать с совпадающими названиями."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Импорт рецептов")
        self.combo = QComboBox()
        for label, _strategy in STRATEGY_OPTIONS:
            self.combo.addItem(label)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Найдены рецепты с совпадающими названиями. Что делать?"))
        layout.addWidget(self.combo)
        layout.addWidget(buttons)

    def strategy(self) -> DuplicateStrategy:
        """Выбранная стратегия разрешения дубликатов."""
        return STRATEGY_OPTIONS[self.combo.currentIndex()][1]
