"""Тесты диалога выбора стратегии импорта (FR-11)."""

from recipelib.domain.import_export import DuplicateStrategy
from recipelib.ui.import_dialog import ImportStrategyDialog


def test_default_strategy_is_copy(qtbot) -> None:  # type: ignore[no-untyped-def]
    dialog = ImportStrategyDialog()
    qtbot.addWidget(dialog)
    assert dialog.strategy() is DuplicateStrategy.COPY


def test_selecting_update(qtbot) -> None:  # type: ignore[no-untyped-def]
    dialog = ImportStrategyDialog()
    qtbot.addWidget(dialog)
    dialog.combo.setCurrentIndex(1)
    assert dialog.strategy() is DuplicateStrategy.UPDATE


def test_selecting_skip(qtbot) -> None:  # type: ignore[no-untyped-def]
    dialog = ImportStrategyDialog()
    qtbot.addWidget(dialog)
    dialog.combo.setCurrentIndex(2)
    assert dialog.strategy() is DuplicateStrategy.SKIP
