"""Диалог редактирования рецепта (FR-01, FR-02, FR-07, FR-10).

Форма всех полей п.4.1: название, категория, время, порции, теги, ингредиенты,
шаги, заметка. При сохранении данные проверяются и попадают в историю редактора
(отмена/повтор), после чего сохраняются.
"""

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
        self._build_widgets()
        self._build_layout()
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
        self.buttons.accepted.connect(self.save)
        self.buttons.rejected.connect(self.reject)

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

    def load_recipe(self, recipe: Recipe) -> None:
        """Заполнить поля значениями рецепта."""
        self.title_edit.setText(recipe.title)
        self.category_box.setCurrentText(recipe.category)
        self.time_edit.setText("" if recipe.cooking_time is None else str(recipe.cooking_time))
        self.servings_spin.setValue(recipe.servings)
        self.tags_edit.setText(format_tags(recipe.tags))
        self.steps_edit.setPlainText(format_steps(recipe.steps))
        self.note_edit.setPlainText(recipe.note or "")
        self._fill_ingredients(recipe.ingredients)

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
