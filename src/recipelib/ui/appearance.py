"""Масштабирование интерфейса (NFR-07).

Поддерживается масштаб шрифта 100–200 %; значение вне диапазона ограничивается.
"""

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

BASE_FONT_POINT_SIZE = 10
MIN_SCALE_PERCENT = 100
MAX_SCALE_PERCENT = 200
SCALE_STEP_PERCENT = 10


def clamp_scale(percent: int) -> int:
    """Ограничить масштаб диапазоном 100–200 %."""
    return max(MIN_SCALE_PERCENT, min(MAX_SCALE_PERCENT, percent))


def scaled_point_size(base: int, percent: int) -> int:
    """Размер шрифта для заданного масштаба в процентах."""
    return max(1, round(base * clamp_scale(percent) / 100))


def apply_font_scale(
    application: QApplication, percent: int, base: int = BASE_FONT_POINT_SIZE
) -> None:
    """Применить масштаб шрифта ко всему приложению."""
    font: QFont = application.font()
    font.setPointSize(scaled_point_size(base, percent))
    application.setFont(font)
