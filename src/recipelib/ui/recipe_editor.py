"""Контроллер редактора рецепта (FR-02, FR-07).

Держит текущее состояние редактируемого рецепта, историю отмены/повтора на
20 действий и автосохранение черновика.
"""

from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QObject, QTimer, Signal

from recipelib.application.draft_service import DraftService
from recipelib.application.photo_service import PhotoService
from recipelib.application.ports import PhotoStorage
from recipelib.application.recipe_service import RecipeService, RecipeValidationError
from recipelib.domain.recipe import Recipe
from recipelib.domain.undo import UndoStack
from recipelib.domain.validation import ValidationError, validate

AUTOSAVE_INTERVAL_MS = 30_000
UNDO_LIMIT = 20


class RecipeEditorController(QObject):
    """Состояние и действия редактора рецепта."""

    draft_saved = Signal()

    def __init__(
        self,
        service: RecipeService,
        drafts: DraftService,
        recipe: Recipe,
        parent: QObject | None = None,
        autosave_interval_ms: int = AUTOSAVE_INTERVAL_MS,
        photos: PhotoService | None = None,
    ) -> None:
        super().__init__(parent)
        self._service = service
        self._drafts = drafts
        self._photos = photos
        self._history: UndoStack[Recipe] = UndoStack(recipe, limit=UNDO_LIMIT)
        self._saved_id = recipe.id
        self._timer = QTimer(self)
        self._timer.setInterval(autosave_interval_ms)
        self._timer.timeout.connect(self.save_draft)

    @property
    def recipe(self) -> Recipe:
        """Текущее состояние рецепта."""
        return self._history.current

    @property
    def can_undo(self) -> bool:
        return self._history.can_undo

    @property
    def can_redo(self) -> bool:
        return self._history.can_redo

    @property
    def autosave_interval_ms(self) -> int:
        return self._timer.interval()

    @property
    def is_autosaving(self) -> bool:
        """Идёт ли автосохранение черновика."""
        return self._timer.isActive()

    @property
    def photo_storage(self) -> PhotoStorage | None:
        """Хранилище фотографий, если оно подключено."""
        return self._photos.storage if self._photos is not None else None

    def attach_photo(self, source: str | Path) -> str:
        """Привязать фотографию к сохранённому рецепту (FR-13)."""
        if self._photos is None or self._saved_id is None:
            raise RuntimeError("Фотографию можно привязать только к сохранённому рецепту")
        name = self._photos.attach(self._saved_id, source)
        self._history.do(replace(self.recipe, photo_path=name))
        return name

    def remove_photo(self) -> None:
        """Убрать фотографию у сохранённого рецепта (FR-13)."""
        if self._photos is None or self._saved_id is None:
            return
        self._photos.remove(self._saved_id)
        self._history.do(replace(self.recipe, photo_path=None))

    def edit(self, recipe: Recipe) -> None:
        """Зафиксировать новое состояние рецепта в истории (FR-07)."""
        self._history.do(recipe)

    def undo(self) -> Recipe:
        """Отменить последнее действие (FR-07)."""
        return self._history.undo()

    def redo(self) -> Recipe:
        """Повторить отменённое действие (FR-07)."""
        return self._history.redo()

    def errors(self) -> list[ValidationError]:
        """Нарушения в текущем состоянии рецепта (FR-02)."""
        return validate(self.recipe)

    def start_autosave(self) -> None:
        """Запустить таймер автосохранения черновика (FR-07)."""
        self._timer.start()

    def stop_autosave(self) -> None:
        """Остановить таймер автосохранения."""
        self._timer.stop()

    def save_draft(self) -> None:
        """Сохранить черновик (автосохранение или при закрытии)."""
        self._drafts.save(self.recipe)
        self.draft_saved.emit()

    def save(self) -> int:
        """Проверить и сохранить рецепт; очистить черновик (FR-01/02/07)."""
        errors = self.errors()
        if errors:
            raise RecipeValidationError(errors)
        if self._saved_id is None:
            self._saved_id = self._service.create(self.recipe)
        else:
            self._service.update(self._saved_id, self.recipe)
        self._drafts.clear()
        return self._saved_id
