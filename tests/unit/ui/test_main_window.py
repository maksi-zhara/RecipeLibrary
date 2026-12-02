"""Тесты действий главного окна."""

import json
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from PySide6.QtWidgets import QMessageBox

from recipelib.application.transfer_service import ImportSummary
from recipelib.domain.import_export import SchemaVersionError
from recipelib.domain.recipe import Ingredient, Recipe
from recipelib.ui.main_window import VIEW_ALL, WINDOW_TITLE, MainWindow


def make_recipe(title: str = "Борщ", **overrides: object) -> Recipe:
    base: dict[str, object] = {
        "id": 1,
        "title": title,
        "ingredients": [Ingredient(name="Свёкла")],
        "steps": ["шаг"],
    }
    base.update(overrides)
    return Recipe(**base)  # type: ignore[arg-type]


@pytest.fixture
def context() -> MagicMock:
    return MagicMock()


def select_first(window, *recipes) -> None:  # type: ignore[no-untyped-def]
    window.model.set_recipes(list(recipes))
    window.view.list.setCurrentIndex(window.model.index(0, 0))


@pytest.fixture
def window(context: MagicMock, qtbot):  # type: ignore[no-untyped-def]
    widget = MainWindow(context)
    qtbot.addWidget(widget)
    return widget


class TestBasic:
    def test_window_title(self, window) -> None:  # type: ignore[no-untyped-def]
        assert window.windowTitle() == WINDOW_TITLE

    def test_central_widget_is_list_view(self, window) -> None:  # type: ignore[no-untyped-def]
        assert window.centralWidget() is window.view

    def test_model_filled_on_start(self, context: MagicMock, qtbot) -> None:  # type: ignore[no-untyped-def]
        context.recipes.search.return_value = [make_recipe("Борщ"), make_recipe("Щи")]
        widget = MainWindow(context)
        qtbot.addWidget(widget)
        assert widget.model.rowCount() == 2


class TestViews:
    def test_show_favorites(self, window, context: MagicMock) -> None:  # type: ignore[no-untyped-def]
        context.recipes.favorites.return_value = [make_recipe("Борщ")]
        window.show_favorites()
        assert window.model.rowCount() == 1

    def test_show_trash(self, window, context: MagicMock) -> None:  # type: ignore[no-untyped-def]
        context.recipes.trash.return_value = [make_recipe("Борщ")]
        window.show_trash()
        assert window.model.rowCount() == 1


class TestActions:
    def test_move_to_trash(self, window, context: MagicMock) -> None:  # type: ignore[no-untyped-def]
        window.move_to_trash(make_recipe(id=5))
        context.recipes.move_to_trash.assert_called_once_with(5)

    def test_restore(self, window, context: MagicMock) -> None:  # type: ignore[no-untyped-def]
        window.restore(make_recipe(id=5))
        context.recipes.restore.assert_called_once_with(5)

    def test_toggle_favorite_turns_on(self, window, context: MagicMock) -> None:  # type: ignore[no-untyped-def]
        window.toggle_favorite(make_recipe(id=5, is_favorite=False))
        context.recipes.set_favorite.assert_called_once_with(5, True)

    def test_toggle_favorite_turns_off(self, window, context: MagicMock) -> None:  # type: ignore[no-untyped-def]
        window.toggle_favorite(make_recipe(id=5, is_favorite=True))
        context.recipes.set_favorite.assert_called_once_with(5, False)

    def test_missing_id_is_rejected(self, window) -> None:  # type: ignore[no-untyped-def]
        with pytest.raises(ValueError, match="идентификатор"):
            window.move_to_trash(make_recipe(id=None))

    def test_attach_photo(self, window, context: MagicMock) -> None:  # type: ignore[no-untyped-def]
        context.photos.attach.return_value = "5.jpg"
        assert window.attach_photo(make_recipe(id=5), "/tmp/p.jpg") == "5.jpg"


class TestEditor:
    def test_new_recipe_opens_empty_editor(self, window) -> None:  # type: ignore[no-untyped-def]
        dialog = window.new_recipe()
        assert dialog.controller.recipe.title == ""

    def test_edit_recipe_loads_values(self, window) -> None:  # type: ignore[no-untyped-def]
        dialog = window.edit_recipe(make_recipe(title="Борщ"))
        assert dialog.title_edit.text() == "Борщ"

    def test_accepted_editor_refreshes_list(self, window, context: MagicMock) -> None:  # type: ignore[no-untyped-def]
        dialog = window.new_recipe()
        dialog.accept()
        context.recipes.search.assert_called()


class TestDraftRestore:
    def test_no_draft_returns_none(self, window, context: MagicMock) -> None:  # type: ignore[no-untyped-def]
        context.drafts.load.return_value = None
        assert window.maybe_restore_draft() is None

    def test_accepting_opens_editor(self, window, context: MagicMock, monkeypatch) -> None:  # type: ignore[no-untyped-def]
        context.drafts.load.return_value = make_recipe()
        monkeypatch.setattr(
            "recipelib.ui.main_window.QMessageBox.question",
            lambda *args, **kwargs: QMessageBox.StandardButton.Yes,
        )
        dialog = window.maybe_restore_draft()
        assert dialog is not None

    def test_declining_clears_draft(self, window, context: MagicMock, monkeypatch) -> None:  # type: ignore[no-untyped-def]
        context.drafts.load.return_value = make_recipe()
        monkeypatch.setattr(
            "recipelib.ui.main_window.QMessageBox.question",
            lambda *args, **kwargs: QMessageBox.StandardButton.No,
        )
        assert window.maybe_restore_draft() is None
        context.drafts.clear.assert_called_once()


class TestDeleteConfirm:
    def test_delete_confirmed_moves_to_trash(self, window, context: MagicMock, monkeypatch) -> None:  # type: ignore[no-untyped-def]
        monkeypatch.setattr(
            "recipelib.ui.main_window.QMessageBox.question",
            lambda *args, **kwargs: QMessageBox.StandardButton.Yes,
        )
        assert window.confirm_delete(make_recipe(id=5)) is True
        context.recipes.move_to_trash.assert_called_once_with(5)

    def test_delete_declined_does_nothing(self, window, context: MagicMock, monkeypatch) -> None:  # type: ignore[no-untyped-def]
        monkeypatch.setattr(
            "recipelib.ui.main_window.QMessageBox.question",
            lambda *args, **kwargs: QMessageBox.StandardButton.No,
        )
        assert window.confirm_delete(make_recipe(id=5)) is False
        context.recipes.move_to_trash.assert_not_called()

    def test_purge_confirmed(self, window, context: MagicMock, monkeypatch) -> None:  # type: ignore[no-untyped-def]
        monkeypatch.setattr(
            "recipelib.ui.main_window.QMessageBox.question",
            lambda *args, **kwargs: QMessageBox.StandardButton.Yes,
        )
        assert window.confirm_purge(make_recipe(id=5)) is True
        context.recipes.purge.assert_called_once_with(5)


class TestScale:
    def test_default_scale(self, window) -> None:  # type: ignore[no-untyped-def]
        assert window.scale == 100

    def test_zoom_in(self, window) -> None:  # type: ignore[no-untyped-def]
        window.zoom_in()
        assert window.scale == 110

    def test_zoom_out_is_clamped(self, window) -> None:  # type: ignore[no-untyped-def]
        window.zoom_out()
        assert window.scale == 100

    def test_set_scale_is_clamped(self, window) -> None:  # type: ignore[no-untyped-def]
        window.set_scale(500)
        assert window.scale == 200


class TestShortcuts:
    def test_new_action_has_shortcut(self, window) -> None:  # type: ignore[no-untyped-def]
        assert not window.new_action.shortcut().isEmpty()

    def test_favorites_action_shortcut(self, window) -> None:  # type: ignore[no-untyped-def]
        assert window.favorites_view_action.shortcut().toString() == "Ctrl+I"

    def test_favorite_action_shortcut(self, window) -> None:  # type: ignore[no-untyped-def]
        assert window.favorite_action.shortcut().toString() == "Ctrl+D"


class TestStorageWarning:
    def test_warns_when_full(self, window, monkeypatch, tmp_path) -> None:  # type: ignore[no-untyped-def]
        monkeypatch.setattr("recipelib.ui.main_window.should_warn", lambda _directory: True)
        monkeypatch.setattr(
            "recipelib.ui.main_window.QMessageBox.warning", lambda *args, **kwargs: None
        )
        assert window.check_storage(tmp_path) is True

    def test_silent_when_space_left(self, window, monkeypatch, tmp_path) -> None:  # type: ignore[no-untyped-def]
        monkeypatch.setattr("recipelib.ui.main_window.should_warn", lambda _directory: False)
        assert window.check_storage(tmp_path) is False


class TestDeleteSelected:
    def test_no_selection_does_nothing(self, window, context: MagicMock) -> None:  # type: ignore[no-untyped-def]
        assert window.delete_selected() is False
        context.recipes.move_to_trash.assert_not_called()


class TestSelectedActions:
    def test_toggle_favorite_selected(self, window, context: MagicMock) -> None:  # type: ignore[no-untyped-def]
        select_first(window, make_recipe(id=5, is_favorite=False))
        assert window.toggle_favorite_selected() is True
        context.recipes.set_favorite.assert_called_once_with(5, True)

    def test_toggle_favorite_without_selection(self, window) -> None:  # type: ignore[no-untyped-def]
        assert window.toggle_favorite_selected() is False

    def test_restore_selected(self, window, context: MagicMock) -> None:  # type: ignore[no-untyped-def]
        select_first(window, make_recipe(id=5, is_deleted=True))
        assert window.restore_selected() is True
        context.recipes.restore.assert_called_once_with(5)

    def test_purge_selected_confirmed(self, window, context: MagicMock, monkeypatch) -> None:  # type: ignore[no-untyped-def]
        monkeypatch.setattr(
            "recipelib.ui.main_window.QMessageBox.question",
            lambda *args, **kwargs: QMessageBox.StandardButton.Yes,
        )
        select_first(window, make_recipe(id=5, is_deleted=True))
        assert window.purge_selected() is True
        context.recipes.purge.assert_called_once_with(5)

    def test_edit_selected_opens_editor(self, window) -> None:  # type: ignore[no-untyped-def]
        select_first(window, make_recipe(id=5))
        assert window.edit_selected() is not None

    def test_edit_selected_without_selection(self, window) -> None:  # type: ignore[no-untyped-def]
        assert window.edit_selected() is None

    def test_delete_selected_moves_to_trash(self, window, context: MagicMock, monkeypatch) -> None:  # type: ignore[no-untyped-def]
        monkeypatch.setattr(
            "recipelib.ui.main_window.QMessageBox.question",
            lambda *args, **kwargs: QMessageBox.StandardButton.Yes,
        )
        select_first(window, make_recipe(id=5))
        assert window.delete_selected() is True
        context.recipes.move_to_trash.assert_called_once_with(5)


class TestViewMode:
    def test_favorite_refresh_stays_in_favorites(self, window, context: MagicMock) -> None:  # type: ignore[no-untyped-def]
        context.recipes.favorites.return_value = [make_recipe(id=5)]
        window.show_favorites()
        window.refresh_current_view()
        assert context.recipes.favorites.call_count == 2

    def test_trash_refresh_stays_in_trash(self, window, context: MagicMock) -> None:  # type: ignore[no-untyped-def]
        context.recipes.trash.return_value = []
        window.show_trash()
        window.refresh_current_view()
        assert context.recipes.trash.call_count == 2

    def test_default_refresh_uses_search(self, window, context: MagicMock) -> None:  # type: ignore[no-untyped-def]
        window.refresh_current_view()
        context.recipes.search.assert_called()


class TestImportExportErrors:
    def test_bad_version_reports_error(self, window, monkeypatch, tmp_path) -> None:  # type: ignore[no-untyped-def]
        monkeypatch.setattr("recipelib.ui.main_window.QMessageBox.critical", lambda *args: None)
        window.context.transfers.import_text.side_effect = SchemaVersionError(
            "Несовместимая версия"
        )
        source = tmp_path / "bad.json"
        source.write_text('{"schema_version": "9.0", "recipes": []}', encoding="utf-8")
        assert window.import_from_file(source) is None

    def test_malformed_json_reports_error(self, window, monkeypatch, tmp_path) -> None:  # type: ignore[no-untyped-def]
        monkeypatch.setattr("recipelib.ui.main_window.QMessageBox.critical", lambda *args: None)
        window.context.transfers.import_text.side_effect = json.JSONDecodeError("битый json", "", 0)
        source = tmp_path / "bad.json"
        source.write_text("не json", encoding="utf-8")
        assert window.import_from_file(source) is None

    def test_valid_import_returns_summary(self, window, context: MagicMock, tmp_path) -> None:  # type: ignore[no-untyped-def]
        context.transfers.import_text.return_value = ImportSummary(added=2)
        source = tmp_path / "ok.json"
        source.write_text('{"schema_version": "1.0", "recipes": []}', encoding="utf-8")
        summary = window.import_from_file(source)
        assert summary is not None
        assert summary.added == 2

    def test_export_failure_reports_error(self, window, monkeypatch, tmp_path) -> None:  # type: ignore[no-untyped-def]
        monkeypatch.setattr("recipelib.ui.main_window.QMessageBox.critical", lambda *args: None)

        def boom(self, path) -> None:  # type: ignore[no-untyped-def]
            raise OSError("нет места")

        monkeypatch.setattr(MainWindow, "export_recipes", boom)
        assert window.export_to_file(tmp_path / "out.json") is False

    def test_export_success(self, window, context: MagicMock, tmp_path) -> None:  # type: ignore[no-untyped-def]
        context.transfers.export_all.return_value = "{}"
        assert window.export_to_file(tmp_path / "out.json") is True


class TestEditorLifecycle:
    def test_closing_window_saves_draft(self, window, context: MagicMock) -> None:  # type: ignore[no-untyped-def]
        window.new_recipe()
        window.close()
        context.drafts.save.assert_called()

    def test_new_recipe_switches_to_all_view(self, window, context: MagicMock) -> None:  # type: ignore[no-untyped-def]
        window.show_favorites()
        dialog = window.new_recipe()
        dialog.accept()
        assert window.view_mode == VIEW_ALL

    def test_zoom_reports_status(self, window) -> None:  # type: ignore[no-untyped-def]
        window.zoom_in()
        assert "110" in window.statusBar().currentMessage()


class TestTransfer:
    def test_export_writes_file(self, window, context: MagicMock, tmp_path: Path) -> None:
        context.transfers.export_all.return_value = "{}"
        target = tmp_path / "out.json"
        window.export_recipes(target)
        assert target.read_text(encoding="utf-8") == "{}"

    def test_import_reads_file_and_refreshes(
        self, window, context: MagicMock, tmp_path: Path
    ) -> None:
        context.transfers.import_text.return_value = ImportSummary(added=1)
        source = tmp_path / "in.json"
        source.write_text('{"schema_version": "1.0", "recipes": []}', encoding="utf-8")
        summary = window.import_recipes(source)
        assert summary.added == 1
        context.transfers.import_text.assert_called_once()
