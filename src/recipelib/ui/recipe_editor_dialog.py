"""Диалог редактирования рецепта (FR-01, FR-02, FR-07, FR-10).

Форма всех полей п.4.1: название, категория, время, порции, теги, ингредиенты,
шаги, заметка. Поддерживаются отмена/повтор (Ctrl+Z / Ctrl+Shift+Z),
автосохранение черновика (раз в 30 с и при закрытии) и пересчёт ингредиентов
при изменении числа порций.
"""

from PySide6.QtGui import QCloseEvent, QKeySequence, QShortcut, QShowEvent
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from recipelib.domain.recipe import CATEGORIES, Ingredient, Recipe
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

INGREDIENT_HEADERS = ("Название", "Количество", "Единица")


class RecipeEditorDialog(QDialog):
    """Форма редактирования одного рецепта."""

    def __init__(self, controller: RecipeEditorController, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.controller = controller
        self._base_recipe = controller.recipe
        self._loading = False
        self._build_widgets()
        self._build_layout()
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
        self.steps_edit = QPlainTextEdit()
        self.note_edit = QPlainTextEdit()
        self.errors_label = QLabel()
        self.errors_label.setVisible(False)
        self.errors_label.setWordWrap(True)
        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )

    def _build_layout(self) -> None:
        form = QFormLayout()
        form.addRow("Название", self.title_edit)
        form.addRow("Категория", self.category_box)
        form.addRow("Время, мин", self.time_edit)
        form.addRow("Порций", self.servings_spin)
        form.addRow("Теги", self.tags_edit)
        form.addRow("Ингредиенты", self.ingredients_table)
        form.addRow("Шаги", self.steps_edit)
        form.addRow("Заметка", self.note_edit)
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
        finally:
            self._loading = False

    def _fill_ingredients(self, ingredients: list[Ingredient]) -> None:
        self.ingredients_table.setRowCount(0)
        for ingredient in ingredients:
            row = self.ingredients_table.rowCount()
            self.ingredients_table.insertRow(row)
            self.ingredients_table.setItem(row, 0, QTableWidgetItem(ingredient.name))
            self.ingredients_table.setItem(
                row, 1, QTableWidgetItem(format_amount(ingredient.amount))
            )
            self.ingredients_table.setItem(row, 2, QTableWidgetItem(ingredient.unit))

    def to_recipe(self) -> Recipe:
        """Собрать рецепт из значений формы."""
        ingredients = [
            Ingredient(
                name=self._cell(row, 0),
                amount=parse_amount(self._cell(row, 1)),
                unit=self._cell(row, 2) or "г",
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
        self.accept()

    def show_errors(self, messages: list[str]) -> None:
        """Показать сообщения об ошибках."""
        self.errors_label.setText("\n".join(messages))
        self.errors_label.setVisible(True)
