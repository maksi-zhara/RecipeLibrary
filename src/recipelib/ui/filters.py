"""Виджет фильтра по категориям (FR-05).

Несколько категорий выбираются флажками; выбор сообщается сигналом.
"""

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QCheckBox, QVBoxLayout, QWidget

from recipelib.domain.recipe import CATEGORIES


class CategoryFilter(QWidget):
    """Список категорий с флажками."""

    selection_changed = Signal(list)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self._boxes: dict[str, QCheckBox] = {}
        for category in CATEGORIES:
            box = QCheckBox(category)
            box.toggled.connect(self._emit_selection)
            self._boxes[category] = box
            layout.addWidget(box)

    def selected(self) -> list[str]:
        """Выбранные категории."""
        return [category for category, box in self._boxes.items() if box.isChecked()]

    def set_selected(self, categories: list[str]) -> None:
        """Программно отметить категории."""
        for category, box in self._boxes.items():
            box.setChecked(category in categories)

    def _emit_selection(self) -> None:
        self.selection_changed.emit(self.selected())
