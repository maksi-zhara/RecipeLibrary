"""Диалог редактирования рецепта (FR-01, FR-02, FR-07, FR-10).

Форма всех полей п.4.1: название, категория, время, порции, теги, ингредиенты,
шаги, заметка. Поддерживаются отмена/повтор (Ctrl+Z / Ctrl+Shift+Z),
автосохранение черновика (раз в 30 с и при закрытии) и пересчёт ингредиентов
при изменении числа порций.
"""

from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QCloseEvent, QKeySequence, QPixmap, QShortcut, QShowEvent
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from recipelib.domain.photos import PhotoError
from recipelib.domain.recipe import CATEGORIES, UNITS, Ingredient, Recipe
from recipelib.domain.scaling import scale_recipe
from recipelib.ui.editor_fields import (
    format_amount,
    format_steps,
    format_tags,
    parse_amount,
    parse_optional_int,
    parse_steps,
    parse_tags,
)
from recipelib.ui.recipe_editor import RecipeEditorController
from recipelib.ui.thumbnails import THUMBNAIL_SIZE, load_thumbnail, placeholder_pixmap

INGREDIENT_HEADERS = ("Название", "Количество", "Единица")
DEFAULT_UNIT = "г"
COMMIT_DELAY_MS = 500


class RecipeEditorDialog(QDialog):
    """Форма редактирования одного рецепта."""

    def __init__(self, controller: RecipeEditorController, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.controller = controller
        self._base_recipe = controller.recipe
        self._loading = False
        self._pending_photo: Path | None = None
        self._photo_removed = False
        self._build_widgets()
        self._build_layout()
        self._commit_timer = QTimer(self)
        self._commit_timer.setSingleShot(True)
        self._commit_timer.setInterval(COMMIT_DELAY_MS)
        self._commit_timer.timeout.connect(self.commit)
        self._connect_signals()
        self.load_recipe(controller.recipe)

    def _build_widgets(self) -> None:
        self.title_edit = QLineEdit()
        self.category_box = QComboBox()
        self.category_box.addItems(CATEGORIES)
        self.time_edit = QLineEdit()
        self.time_edit.setPlaceholderText("не задано")
        self.servings_spin = QSpinBox()
        self.servings_spin.setRange(1, 100)
        self.tags_edit = QLineEdit()
        self.tags_edit.setPlaceholderText("через запятую")
        self.ingredients_table = QTableWidget(0, len(INGREDIENT_HEADERS))
        self.ingredients_table.setHorizontalHeaderLabels(INGREDIENT_HEADERS)
        self.add_ingredient_button = QPushButton("Добавить ингредиент")
        self.remove_ingredient_button = QPushButton("Удалить ингредиент")
        self.steps_edit = QPlainTextEdit()
        self.steps_edit.setPlaceholderText("по одному шагу на строку")
        self.note_edit = QPlainTextEdit()
        self.photo_preview = QLabel()
        self.photo_preview.setFixedSize(THUMBNAIL_SIZE, THUMBNAIL_SIZE)
        self.photo_status = QLabel()
        self.choose_photo_button = QPushButton("Выбрать фото…")
        self.remove_photo_button = QPushButton("Убрать фото")
        self.errors_label = QLabel()
        self.errors_label.setVisible(False)
        self.errors_label.setWordWrap(True)
        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )

    def _build_layout(self) -> None:
        ingredients_box = QWidget()
        ingredients_layout = QVBoxLayout(ingredients_box)
        ingredients_layout.setContentsMargins(0, 0, 0, 0)
        ingredients_layout.addWidget(self.ingredients_table)
        ingredient_buttons = QHBoxLayout()
        ingredient_buttons.addWidget(self.add_ingredient_button)
        ingredient_buttons.addWidget(self.remove_ingredient_button)
        ingredients_layout.addLayout(ingredient_buttons)

        photo_box = QWidget()
        photo_layout = QHBoxLayout(photo_box)
        photo_layout.setContentsMargins(0, 0, 0, 0)
        photo_layout.addWidget(self.photo_preview)
        photo_layout.addWidget(self.photo_status)
        photo_layout.addWidget(self.choose_photo_button)
        photo_layout.addWidget(self.remove_photo_button)

        form = QFormLayout()
        form.addRow("Название", self.title_edit)
        form.addRow("Категория", self.category_box)
        form.addRow("Время, мин", self.time_edit)
        form.addRow("Порций", self.servings_spin)
        form.addRow("Теги", self.tags_edit)
        form.addRow("Ингредиенты", ingredients_box)
        form.addRow("Шаги", self.steps_edit)
        form.addRow("Заметка", self.note_edit)
        form.addRow("Фотография", photo_box)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.errors_label)
        layout.addWidget(self.buttons)

    def _connect_signals(self) -> None:
        self.buttons.accepted.connect(self.save)
        self.buttons.rejected.connect(self.reject)
        self.servings_spin.valueChanged.connect(self.apply_servings)
        self.title_edit.editingFinished.connect(self.commit)
        self.time_edit.editingFinished.connect(self.commit)
        self.tags_edit.editingFinished.connect(self.commit)
        self.ingredients_table.itemChanged.connect(self._on_item_changed)
        self.steps_edit.textChanged.connect(self._schedule_commit)
        self.note_edit.textChanged.connect(self._schedule_commit)
        self.add_ingredient_button.clicked.connect(self.add_ingredient)
        self.remove_ingredient_button.clicked.connect(self.remove_ingredient)
        self.choose_photo_button.clicked.connect(self.choose_photo_via_dialog)
        self.remove_photo_button.clicked.connect(self.remove_photo)
        self.undo_shortcut = QShortcut(QKeySequence.StandardKey.Undo, self)
        self.undo_shortcut.activated.connect(self.undo)
        self.redo_shortcut = QShortcut(QKeySequence.StandardKey.Redo, self)
        self.redo_shortcut.activated.connect(self.redo)

    def load_recipe(self, recipe: Recipe) -> None:
        """Заполнить поля значениями рецепта."""
        self._loading = True
        try:
            self._base_recipe = recipe
            self.title_edit.setText(recipe.title)
            self.category_box.setCurrentText(recipe.category)
            self.time_edit.setText("" if recipe.cooking_time is None else str(recipe.cooking_time))
            self.servings_spin.setValue(recipe.servings)
            self.tags_edit.setText(format_tags(recipe.tags))
            self.steps_edit.setPlainText(format_steps(recipe.steps))
            self.note_edit.setPlainText(recipe.note or "")
            self._fill_ingredients(recipe.ingredients)
            self._pending_photo = None
            self._photo_removed = False
            self._update_photo_preview()
        finally:
            self._loading = False

    def _fill_ingredients(self, ingredients: list[Ingredient]) -> None:
        self.ingredients_table.setRowCount(0)
        for ingredient in ingredients:
            self._append_ingredient_row(
                ingredient.name, format_amount(ingredient.amount), ingredient.unit
            )

    def _append_ingredient_row(self, name: str, amount: str, unit: str) -> None:
        row = self.ingredients_table.rowCount()
        self.ingredients_table.insertRow(row)
        self.ingredients_table.setItem(row, 0, QTableWidgetItem(name))
        self.ingredients_table.setItem(row, 1, QTableWidgetItem(amount))
        combo = QComboBox()
        combo.addItems(UNITS)
        combo.setCurrentText(unit if unit in UNITS else DEFAULT_UNIT)
        combo.currentTextChanged.connect(lambda _text: self.commit())
        self.ingredients_table.setCellWidget(row, 2, combo)

    def add_ingredient(self) -> None:
        """Добавить пустую строку ингредиента."""
        self._loading = True
        try:
            self._append_ingredient_row("", "по вкусу", DEFAULT_UNIT)
        finally:
            self._loading = False

    def remove_ingredient(self) -> None:
        """Удалить выбранную строку ингредиента."""
        row = self.ingredients_table.currentRow()
        if row < 0:
            row = self.ingredients_table.rowCount() - 1
        if row < 0:
            return
        self._loading = True
        try:
            self.ingredients_table.removeRow(row)
        finally:
            self._loading = False
        self.commit()

    def to_recipe(self) -> Recipe:
        """Собрать рецепт из значений формы."""
        ingredients = [
            Ingredient(
                name=self._cell(row, 0),
                amount=parse_amount(self._cell(row, 1)),
                unit=self._unit(row),
            )
            for row in range(self.ingredients_table.rowCount())
        ]
        note = self.note_edit.toPlainText().strip()
        return Recipe(
            id=self.controller.recipe.id,
            title=self.title_edit.text(),
            ingredients=ingredients,
            steps=parse_steps(self.steps_edit.toPlainText()),
            category=self.category_box.currentText(),
            tags=parse_tags(self.tags_edit.text()),
            cooking_time=parse_optional_int(self.time_edit.text()),
            servings=self.servings_spin.value(),
            photo_path=self.controller.recipe.photo_path,
            note=note or None,
        )

    def _cell(self, row: int, column: int) -> str:
        item = self.ingredients_table.item(row, column)
        return item.text().strip() if item is not None else ""

    def _unit(self, row: int) -> str:
        combo = self.ingredients_table.cellWidget(row, 2)
        if isinstance(combo, QComboBox):
            return combo.currentText()
        return self._cell(row, 2) or DEFAULT_UNIT

    def commit(self) -> None:
        """Зафиксировать текущее состояние формы в истории (FR-07)."""
        if self._loading:
            return
        try:
            recipe = self.to_recipe()
        except ValueError:
            return
        if recipe != self.controller.recipe:
            self.controller.edit(recipe)

    def _on_item_changed(self, _item: QTableWidgetItem) -> None:
        self.commit()

    def _schedule_commit(self) -> None:
        """Отложить фиксацию изменений (шаги и заметка) в истории (FR-07)."""
        if self._loading:
            return
        self._commit_timer.start()

    @property
    def pending_commit(self) -> bool:
        """Есть ли отложенная фиксация изменений."""
        return self._commit_timer.isActive()

    def undo(self) -> None:
        """Отменить последнее действие (FR-07)."""
        if self.controller.can_undo:
            self.load_recipe(self.controller.undo())

    def redo(self) -> None:
        """Повторить отменённое действие (FR-07)."""
        if self.controller.can_redo:
            self.load_recipe(self.controller.redo())

    def apply_servings(self, new_servings: int) -> None:
        """Пересчитать ингредиенты под новое число порций (FR-10)."""
        if self._loading:
            return
        scaled = scale_recipe(self._base_recipe, new_servings)
        self._loading = True
        try:
            self._fill_ingredients(scaled.ingredients)
        finally:
            self._loading = False

    def choose_photo(self, path: str | Path) -> None:
        """Запомнить выбранную фотографию (привяжется при сохранении)."""
        self._pending_photo = Path(path)
        self._photo_removed = False
        self._update_photo_preview()

    def choose_photo_via_dialog(self) -> None:
        """Выбрать файл фотографии (FR-13)."""
        path, _ = QFileDialog.getOpenFileName(
            self, "Фотография рецепта", "", "Изображения (*.jpg *.jpeg *.png)"
        )
        if path:
            self.choose_photo(path)

    def remove_photo(self) -> None:
        """Отметить фотографию на удаление при сохранении (FR-13)."""
        self._pending_photo = None
        self._photo_removed = True
        self._update_photo_preview()

    def _update_photo_preview(self) -> None:
        storage = self.controller.photo_storage
        current = None if self._photo_removed else self.controller.recipe.photo_path
        if self._pending_photo is not None:
            pixmap = QPixmap(str(self._pending_photo))
            if pixmap.isNull():
                pixmap = placeholder_pixmap()
            else:
                pixmap = pixmap.scaled(
                    THUMBNAIL_SIZE,
                    THUMBNAIL_SIZE,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            self.photo_status.setText(self._pending_photo.name)
        elif storage is not None and current:
            pixmap = load_thumbnail(storage, current)
            self.photo_status.setText(current)
        else:
            pixmap = placeholder_pixmap()
            self.photo_status.setText("нет фотографии")
        self.photo_preview.setPixmap(pixmap)

    def _apply_photo(self) -> bool:
        try:
            if self._pending_photo is not None:
                self.controller.attach_photo(self._pending_photo)
                self._pending_photo = None
            elif self._photo_removed:
                self.controller.remove_photo()
            self._photo_removed = False
        except (PhotoError, RuntimeError) as error:
            self.show_errors([str(error)])
            return False
        return True

    def start_autosave(self) -> None:
        """Запустить автосохранение черновика (FR-07)."""
        self.controller.start_autosave()

    def stop_autosave(self) -> None:
        """Остановить автосохранение черновика."""
        self.controller.stop_autosave()

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        self.start_autosave()

    def closeEvent(self, event: QCloseEvent) -> None:
        self.controller.save_draft()
        self.stop_autosave()
        super().closeEvent(event)

    def save(self) -> None:
        """Проверить форму и сохранить рецепт."""
        try:
            recipe = self.to_recipe()
        except ValueError as error:
            self.show_errors([f"Некорректное значение: {error}"])
            return
        self.controller.edit(recipe)
        errors = self.controller.errors()
        if errors:
            self.show_errors([error.message for error in errors])
            return
        self.controller.save()
        if not self._apply_photo():
            return
        self.accept()

    def show_errors(self, messages: list[str]) -> None:
        """Показать сообщения об ошибках."""
        self.errors_label.setText("\n".join(messages))
        self.errors_label.setVisible(True)
