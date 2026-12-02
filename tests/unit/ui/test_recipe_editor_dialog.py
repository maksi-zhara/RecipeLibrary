"""Тесты диалога редактора рецепта (FR-01, FR-02, FR-07)."""

from unittest.mock import MagicMock

import pytest
from PySide6.QtWidgets import QComboBox, QDialog

from recipelib.domain.recipe import Ingredient, Recipe
from recipelib.ui.recipe_editor import RecipeEditorController
from recipelib.ui.recipe_editor_dialog import RecipeEditorDialog


def make_recipe(**overrides: object) -> Recipe:
    base: dict[str, object] = {
        "title": "Борщ",
        "ingredients": [Ingredient(name="Свёкла", amount=200, unit="г")],
        "steps": ["Нарезать", "Варить"],
        "category": "Супы",
        "tags": ["суп"],
        "cooking_time": 40,
        "servings": 4,
        "note": "классика",
    }
    base.update(overrides)
    return Recipe(**base)  # type: ignore[arg-type]


@pytest.fixture
def service() -> MagicMock:
    return MagicMock()


@pytest.fixture
def drafts() -> MagicMock:
    return MagicMock()


@pytest.fixture
def controller(service: MagicMock, drafts: MagicMock) -> RecipeEditorController:
    return RecipeEditorController(service, drafts, make_recipe())


@pytest.fixture
def dialog(controller: RecipeEditorController, qtbot):  # type: ignore[no-untyped-def]
    widget = RecipeEditorDialog(controller)
    qtbot.addWidget(widget)
    return widget


class TestLoad:
    def test_title(self, dialog) -> None:  # type: ignore[no-untyped-def]
        assert dialog.title_edit.text() == "Борщ"

    def test_category(self, dialog) -> None:  # type: ignore[no-untyped-def]
        assert dialog.category_box.currentText() == "Супы"

    def test_time_and_servings(self, dialog) -> None:  # type: ignore[no-untyped-def]
        assert dialog.time_edit.text() == "40"
        assert dialog.servings_spin.value() == 4

    def test_tags_and_steps(self, dialog) -> None:  # type: ignore[no-untyped-def]
        assert dialog.tags_edit.text() == "суп"
        assert dialog.steps_edit.toPlainText() == "Нарезать\nВарить"

    def test_ingredients_table(self, dialog) -> None:  # type: ignore[no-untyped-def]
        assert dialog.ingredients_table.rowCount() == 1
        assert dialog.ingredients_table.item(0, 0).text() == "Свёкла"
        assert dialog.ingredients_table.item(0, 1).text() == "200"
        assert dialog.ingredients_table.cellWidget(0, 2).currentText() == "г"

    def test_missing_time_is_empty(self, controller, qtbot) -> None:  # type: ignore[no-untyped-def]
        controller.edit(make_recipe(cooking_time=None))
        dialog = RecipeEditorDialog(controller)
        qtbot.addWidget(dialog)
        assert dialog.time_edit.text() == ""


class TestToRecipe:
    def test_round_trip(self, dialog) -> None:  # type: ignore[no-untyped-def]
        assert dialog.to_recipe() == make_recipe()

    def test_to_taste_amount(self, controller, qtbot) -> None:  # type: ignore[no-untyped-def]
        controller.edit(make_recipe(ingredients=[Ingredient(name="Соль", amount=None, unit="г")]))
        dialog = RecipeEditorDialog(controller)
        qtbot.addWidget(dialog)
        assert dialog.ingredients_table.item(0, 1).text() == "по вкусу"
        assert dialog.to_recipe().ingredients[0].amount is None

    def test_empty_note_becomes_none(self, controller, qtbot) -> None:  # type: ignore[no-untyped-def]
        controller.edit(make_recipe(note=None))
        dialog = RecipeEditorDialog(controller)
        qtbot.addWidget(dialog)
        assert dialog.to_recipe().note is None


class TestSave:
    def test_valid_save_is_accepted(self, dialog, service: MagicMock) -> None:  # type: ignore[no-untyped-def]
        dialog.save()
        service.create.assert_called_once()
        assert dialog.result() == QDialog.DialogCode.Accepted

    def test_empty_title_shows_error(self, dialog, service: MagicMock) -> None:  # type: ignore[no-untyped-def]
        dialog.title_edit.setText("")
        dialog.save()
        service.create.assert_not_called()
        assert dialog.errors_label.isHidden() is False
        assert dialog.result() != QDialog.DialogCode.Accepted

    def test_invalid_amount_shows_error(self, dialog, service: MagicMock) -> None:  # type: ignore[no-untyped-def]
        dialog.ingredients_table.item(0, 1).setText("много")
        dialog.save()
        service.create.assert_not_called()

    def test_edited_title_is_saved(self, dialog, service: MagicMock) -> None:  # type: ignore[no-untyped-def]
        dialog.title_edit.setText("Щи")
        dialog.save()
        assert service.create.call_args.args[0].title == "Щи"


class TestUndoRedo:
    def test_commit_then_undo(self, dialog) -> None:  # type: ignore[no-untyped-def]
        dialog.title_edit.setText("Щи")
        dialog.commit()
        assert dialog.controller.recipe.title == "Щи"
        dialog.undo()
        assert dialog.title_edit.text() == "Борщ"

    def test_redo_restores_change(self, dialog) -> None:  # type: ignore[no-untyped-def]
        dialog.title_edit.setText("Щи")
        dialog.commit()
        dialog.undo()
        dialog.redo()
        assert dialog.title_edit.text() == "Щи"

    def test_undo_without_history_is_noop(self, dialog) -> None:  # type: ignore[no-untyped-def]
        dialog.undo()
        assert dialog.title_edit.text() == "Борщ"

    def test_commit_ignores_invalid_values(self, dialog) -> None:  # type: ignore[no-untyped-def]
        dialog.ingredients_table.item(0, 1).setText("много")
        dialog.commit()
        assert dialog.controller.recipe.title == "Борщ"


class TestServings:
    def test_recalculates_ingredients(self, dialog) -> None:  # type: ignore[no-untyped-def]
        dialog.apply_servings(8)
        assert dialog.ingredients_table.item(0, 1).text() == "400"

    def test_load_does_not_rescale(self, dialog) -> None:  # type: ignore[no-untyped-def]
        assert dialog.ingredients_table.item(0, 1).text() == "200"

    def test_pieces_not_below_one(self, controller, qtbot) -> None:  # type: ignore[no-untyped-def]
        controller.edit(make_recipe(ingredients=[Ingredient(name="Яйцо", amount=1, unit="шт.")]))
        dialog = RecipeEditorDialog(controller)
        qtbot.addWidget(dialog)
        dialog.apply_servings(1)
        assert dialog.ingredients_table.item(0, 1).text() == "1"


class TestIngredients:
    def test_add_ingredient_adds_row(self, dialog) -> None:  # type: ignore[no-untyped-def]
        before = dialog.ingredients_table.rowCount()
        dialog.add_ingredient()
        assert dialog.ingredients_table.rowCount() == before + 1

    def test_added_row_has_unit_combo(self, dialog) -> None:  # type: ignore[no-untyped-def]
        dialog.add_ingredient()
        row = dialog.ingredients_table.rowCount() - 1
        combo = dialog.ingredients_table.cellWidget(row, 2)
        assert isinstance(combo, QComboBox)
        assert combo.currentText() == "г"

    def test_remove_ingredient_removes_row(self, dialog) -> None:  # type: ignore[no-untyped-def]
        dialog.add_ingredient()
        dialog.ingredients_table.setCurrentCell(0, 0)
        dialog.remove_ingredient()
        assert dialog.ingredients_table.rowCount() == 1

    def test_unit_is_read_from_combo(self, dialog) -> None:  # type: ignore[no-untyped-def]
        combo = dialog.ingredients_table.cellWidget(0, 2)
        combo.setCurrentText("кг")
        assert dialog.to_recipe().ingredients[0].unit == "кг"

    def test_new_recipe_can_be_completed(
        self, service: MagicMock, drafts: MagicMock, qtbot
    ) -> None:  # type: ignore[no-untyped-def]
        controller = RecipeEditorController(
            service, drafts, Recipe(title="", ingredients=[], steps=[])
        )
        dialog = RecipeEditorDialog(controller)
        qtbot.addWidget(dialog)
        dialog.title_edit.setText("Борщ")
        dialog.add_ingredient()
        dialog.ingredients_table.item(0, 0).setText("Свёкла")
        dialog.ingredients_table.item(0, 1).setText("200")
        dialog.steps_edit.setPlainText("Нарезать")
        dialog.save()
        service.create.assert_called_once()
        saved = service.create.call_args.args[0]
        assert saved.ingredients[0].name == "Свёкла"


class TestAutosave:
    def test_start_autosave(self, dialog) -> None:  # type: ignore[no-untyped-def]
        dialog.start_autosave()
        assert dialog.controller.is_autosaving is True

    def test_stop_autosave(self, dialog) -> None:  # type: ignore[no-untyped-def]
        dialog.start_autosave()
        dialog.stop_autosave()
        assert dialog.controller.is_autosaving is False

    def test_close_saves_draft(self, dialog, drafts: MagicMock) -> None:  # type: ignore[no-untyped-def]
        dialog.close()
        drafts.save.assert_called_once()
