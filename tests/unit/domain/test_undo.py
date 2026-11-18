"""Тесты истории отмены/повтора (FR-07).

Модель — стек снимков состояния с лимитом на число шагов отмены.
Решения по неоднозначностям ТЗ:
- лимит 20 означает не более 20 шагов отмены (то есть до 21 сохранённого
  состояния: исходное плюс 20 изменений);
- при переполнении отбрасывается самое старое состояние;
- новое действие после отмены очищает ветку повтора;
- отмена/повтор за границами истории не меняют состояние.
"""

import pytest

from recipelib.domain.undo import UndoStack


class TestBasicFlow:
    def test_initial_state(self) -> None:
        stack: UndoStack[str] = UndoStack("a")
        assert stack.current == "a"
        assert stack.can_undo is False
        assert stack.can_redo is False

    def test_do_changes_current_and_enables_undo(self) -> None:
        stack: UndoStack[str] = UndoStack("a")
        stack.do("b")
        assert stack.current == "b"
        assert stack.can_undo is True
        assert stack.can_redo is False

    def test_undo_returns_previous_state(self) -> None:
        stack: UndoStack[str] = UndoStack("a")
        stack.do("b")
        assert stack.undo() == "a"
        assert stack.can_redo is True

    def test_redo_returns_next_state(self) -> None:
        stack: UndoStack[str] = UndoStack("a")
        stack.do("b")
        stack.undo()
        assert stack.redo() == "b"

    def test_multiple_steps(self) -> None:
        stack: UndoStack[str] = UndoStack("a")
        for value in ("b", "c", "d"):
            stack.do(value)
        assert stack.current == "d"
        assert [stack.undo(), stack.undo()] == ["c", "b"]
        assert [stack.redo(), stack.redo()] == ["c", "d"]


class TestBoundaries:
    def test_undo_at_start_is_noop(self) -> None:
        stack: UndoStack[str] = UndoStack("a")
        assert stack.undo() == "a"
        assert stack.can_undo is False

    def test_redo_at_end_is_noop(self) -> None:
        stack: UndoStack[str] = UndoStack("a")
        stack.do("b")
        assert stack.redo() == "b"
        assert stack.can_redo is False

    def test_undo_all_the_way_back(self) -> None:
        stack: UndoStack[int] = UndoStack(0)
        for value in range(1, 5):
            stack.do(value)
        for _ in range(10):
            stack.undo()
        assert stack.current == 0


class TestRedoBranch:
    def test_new_action_clears_redo_branch(self) -> None:
        stack: UndoStack[str] = UndoStack("a")
        stack.do("b")
        stack.do("c")
        stack.undo()
        stack.do("d")
        assert stack.can_redo is False
        assert stack.current == "d"
        assert stack.undo() == "b"


class TestLimit:
    def test_default_limit_is_20(self) -> None:
        stack: UndoStack[int] = UndoStack(0)
        for value in range(1, 31):
            stack.do(value)
        for _ in range(20):
            stack.undo()
        assert stack.current == 10
        assert stack.can_undo is False

    def test_oldest_state_dropped_on_overflow(self) -> None:
        stack: UndoStack[int] = UndoStack(0, limit=2)
        for value in (1, 2, 3):
            stack.do(value)
        assert [stack.undo(), stack.undo()] == [2, 1]
        assert stack.can_undo is False

    def test_limit_of_one(self) -> None:
        stack: UndoStack[int] = UndoStack(0, limit=1)
        stack.do(1)
        stack.do(2)
        assert stack.undo() == 1
        assert stack.can_undo is False

    def test_invalid_limit_raises(self) -> None:
        with pytest.raises(ValueError, match="Лимит"):
            UndoStack(0, limit=0)
