"""История отмены и повтора действий (FR-07).

Стек снимков состояния: ``do`` фиксирует новое состояние, ``undo``/``redo``
перемещают указатель. Хранится не более ``limit`` шагов отмены (по умолчанию 20).
"""


class UndoStack[T]:
    """Стек снимков состояния с ограниченной глубиной отмены."""

    def __init__(self, initial: T, limit: int = 20) -> None:
        if limit < 1:
            raise ValueError("Лимит истории должен быть не меньше 1")
        self._limit = limit
        self._undo: list[T] = [initial]
        self._redo: list[T] = []

    @property
    def current(self) -> T:
        """Текущее состояние."""
        return self._undo[-1]

    @property
    def can_undo(self) -> bool:
        return len(self._undo) > 1

    @property
    def can_redo(self) -> bool:
        return bool(self._redo)

    def do(self, state: T) -> T:
        """Зафиксировать новое состояние; ветка повтора очищается."""
        self._undo.append(state)
        if len(self._undo) > self._limit + 1:
            self._undo.pop(0)
        self._redo.clear()
        return self.current

    def undo(self) -> T:
        """Отменить последнее действие и вернуть предыдущее состояние."""
        if self.can_undo:
            self._redo.append(self._undo.pop())
        return self.current

    def redo(self) -> T:
        """Повторить отменённое действие и вернуть следующее состояние."""
        if self._redo:
            self._undo.append(self._redo.pop())
        return self.current
