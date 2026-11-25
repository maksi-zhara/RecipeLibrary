"""Тесты виджета фильтра по категориям (FR-05)."""

from recipelib.ui.filters import CategoryFilter


def test_nothing_selected_by_default(qtbot) -> None:  # type: ignore[no-untyped-def]
    widget = CategoryFilter()
    qtbot.addWidget(widget)
    assert widget.selected() == []


def test_checking_categories_updates_selection(qtbot) -> None:  # type: ignore[no-untyped-def]
    widget = CategoryFilter()
    qtbot.addWidget(widget)
    widget.set_selected(["Супы", "Салаты"])
    assert set(widget.selected()) == {"Супы", "Салаты"}


def test_selection_change_emits_signal(qtbot) -> None:  # type: ignore[no-untyped-def]
    widget = CategoryFilter()
    qtbot.addWidget(widget)
    with qtbot.waitSignal(widget.selection_changed, timeout=1000) as blocker:
        widget.set_selected(["Супы"])
    assert blocker.args == [["Супы"]]
