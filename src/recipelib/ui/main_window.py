"""Главное окно приложения."""

import json
from pathlib import Path

from PySide6.QtCore import QModelIndex, QPoint, Qt
from PySide6.QtGui import QCloseEvent, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QMainWindow,
    QMenu,
    QMessageBox,
    QWidget,
)

from recipelib.application.transfer_service import ImportSummary
from recipelib.domain.import_export import DuplicateStrategy, SchemaVersionError
from recipelib.domain.recipe import Recipe
from recipelib.infrastructure.storage_monitor import should_warn
from recipelib.ui.appearance import (
    MIN_SCALE_PERCENT,
    SCALE_STEP_PERCENT,
    apply_font_scale,
    clamp_scale,
)
from recipelib.ui.bootstrap import AppContext
from recipelib.ui.import_dialog import ImportStrategyDialog
from recipelib.ui.recipe_editor import RecipeEditorController
from recipelib.ui.recipe_editor_dialog import RecipeEditorDialog
from recipelib.ui.recipe_list_controller import RecipeListController
from recipelib.ui.recipe_list_model import RecipeListModel
from recipelib.ui.recipe_list_view import RecipeListView
from recipelib.ui.thumbnails import ThumbnailDelegate

WINDOW_TITLE = "Библиотека рецептов"

VIEW_ALL = "all"
VIEW_FAVORITES = "favorites"
VIEW_TRASH = "trash"


def empty_recipe() -> Recipe:
    """Пустой рецепт для создания нового."""
    return Recipe(title="", ingredients=[], steps=[])


class MainWindow(QMainWindow):
    """Окно со списком рецептов, меню и действиями."""

    def __init__(self, context: AppContext, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.context = context
        self.setWindowTitle(WINDOW_TITLE)
        self._scale = MIN_SCALE_PERCENT
        self._view_mode = VIEW_ALL
        self._editor: RecipeEditorDialog | None = None
        self.model = RecipeListModel()
        self.controller = RecipeListController(context.recipes, self.model)
        self.view = RecipeListView(self.controller, self.model)
        self.view.list.setItemDelegate(ThumbnailDelegate(context.photos.storage))
        self.view.list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.view.list.customContextMenuRequested.connect(self._show_context_menu)
        self.view.list.doubleClicked.connect(self._on_double_clicked)
        self.setCentralWidget(self.view)
        self._build_menu()
        self.show_all()

    # --- меню ---------------------------------------------------------------

    def _build_menu(self) -> None:
        file_menu = self.menuBar().addMenu("Файл")
        self.new_action = file_menu.addAction("Новый рецепт…", self.new_recipe)
        self.new_action.setShortcut(QKeySequence.StandardKey.New)
        self.import_action = file_menu.addAction("Импорт…", self.import_via_dialog)
        self.import_action.setShortcut(QKeySequence.StandardKey.Open)
        self.export_action = file_menu.addAction("Экспорт…", self.export_via_dialog)
        self.export_action.setShortcut(QKeySequence.StandardKey.Save)

        recipe_menu = self.menuBar().addMenu("Рецепт")
        self.edit_action = recipe_menu.addAction("Редактировать", self.edit_selected)
        self.edit_action.setShortcut("Ctrl+E")
        self.favorite_action = recipe_menu.addAction("В избранное", self.toggle_favorite_selected)
        self.favorite_action.setShortcut("Ctrl+D")
        self.delete_action = recipe_menu.addAction("В корзину", self.delete_selected)
        self.delete_action.setShortcut(QKeySequence.StandardKey.Delete)
        self.restore_action = recipe_menu.addAction("Восстановить", self.restore_selected)
        self.restore_action.setShortcut("Ctrl+R")
        self.purge_action = recipe_menu.addAction("Удалить навсегда", self.purge_selected)

        view_menu = self.menuBar().addMenu("Вид")
        view_menu.addAction("Все рецепты", self.show_all)
        self.favorites_view_action = view_menu.addAction("Избранное", self.show_favorites)
        self.favorites_view_action.setShortcut("Ctrl+I")
        self.trash_view_action = view_menu.addAction("Корзина", self.show_trash)
        self.trash_view_action.setShortcut("Ctrl+T")
        self.zoom_in_action = view_menu.addAction("Увеличить шрифт", self.zoom_in)
        self.zoom_in_action.setShortcut(QKeySequence.StandardKey.ZoomIn)
        self.zoom_out_action = view_menu.addAction("Уменьшить шрифт", self.zoom_out)
        self.zoom_out_action.setShortcut(QKeySequence.StandardKey.ZoomOut)

    def _show_context_menu(self, position: QPoint) -> None:
        recipe = self.selected_recipe()
        if recipe is None:
            return
        menu = QMenu(self)
        if recipe.is_deleted:
            menu.addAction("Восстановить", self.restore_selected)
            menu.addAction("Удалить навсегда", self.purge_selected)
        else:
            menu.addAction("Редактировать", self.edit_selected)
            label = "Убрать из избранного" if recipe.is_favorite else "В избранное"
            menu.addAction(label, self.toggle_favorite_selected)
            menu.addAction("В корзину", self.delete_selected)
        menu.exec(self.view.list.viewport().mapToGlobal(position))

    def _on_double_clicked(self, index: QModelIndex) -> None:
        self.edit_recipe(self.model.recipe_at(index.row()))

    # --- масштаб и место ----------------------------------------------------

    @property
    def scale(self) -> int:
        """Текущий масштаб шрифта в процентах."""
        return self._scale

    @property
    def view_mode(self) -> str:
        """Текущий режим просмотра: все / избранное / корзина."""
        return self._view_mode

    def set_scale(self, percent: int) -> None:
        """Задать масштаб шрифта (100–200 %)."""
        self._scale = clamp_scale(percent)
        application = QApplication.instance()
        if isinstance(application, QApplication):
            apply_font_scale(application, self._scale)
        self.statusBar().showMessage(f"Масштаб шрифта: {self._scale} %")

    def zoom_in(self) -> None:
        """Увеличить масштаб шрифта."""
        self.set_scale(self._scale + SCALE_STEP_PERCENT)

    def zoom_out(self) -> None:
        """Уменьшить масштаб шрифта."""
        self.set_scale(self._scale - SCALE_STEP_PERCENT)

    def check_storage(self, data_directory: str | Path) -> bool:
        """Предупредить о заполнении хранилища (NFR-03)."""
        if should_warn(data_directory):
            QMessageBox.warning(self, "Мало места", "Хранилище заполнено более чем на 90 %.")
            return True
        return False

    # --- редактор -----------------------------------------------------------

    def open_editor(self, recipe: Recipe) -> RecipeEditorDialog:
        """Открыть диалог редактора; после сохранения обновить список."""
        controller = RecipeEditorController(
            self.context.recipes, self.context.drafts, recipe, photos=self.context.photos
        )
        dialog = RecipeEditorDialog(controller, self)
        self._editor = dialog
        if recipe.id is None:
            dialog.accepted.connect(self.show_all)
        else:
            dialog.accepted.connect(self.refresh_current_view)
        dialog.finished.connect(self._clear_editor)
        dialog.open()
        return dialog

    def _clear_editor(self, _result: int = 0) -> None:
        if self._editor is not None:
            self._editor.stop_autosave()
        self._editor = None

    def closeEvent(self, event: QCloseEvent) -> None:
        """Сохранить черновик открытого редактора при выходе (FR-07)."""
        if self._editor is not None:
            self._editor.controller.save_draft()
        super().closeEvent(event)

    def new_recipe(self) -> RecipeEditorDialog:
        """Открыть редактор для нового рецепта (FR-01)."""
        return self.open_editor(empty_recipe())

    def edit_recipe(self, recipe: Recipe) -> RecipeEditorDialog:
        """Открыть редактор существующего рецепта (FR-07)."""
        return self.open_editor(recipe)

    def edit_selected(self) -> RecipeEditorDialog | None:
        """Редактировать выбранный рецепт."""
        recipe = self.selected_recipe()
        if recipe is None:
            return None
        return self.edit_recipe(recipe)

    def maybe_restore_draft(self) -> RecipeEditorDialog | None:
        """Предложить восстановить черновик при запуске (FR-07)."""
        draft = self.context.drafts.load()
        if draft is None:
            return None
        answer = QMessageBox.question(
            self,
            "Восстановление черновика",
            "Найден несохранённый черновик. Восстановить?",
        )
        if answer == QMessageBox.StandardButton.Yes:
            return self.open_editor(draft)
        self.context.drafts.clear()
        return None

    # --- выбор в списке -----------------------------------------------------

    def selected_recipe(self) -> Recipe | None:
        """Рецепт, выбранный в списке."""
        index = self.view.list.currentIndex()
        if not index.isValid():
            return None
        return self.model.recipe_at(index.row())

    # --- режимы просмотра ---------------------------------------------------

    def show_all(self) -> None:
        """Показать все рецепты (FR-03)."""
        self._view_mode = VIEW_ALL
        self.controller.refresh()

    def show_favorites(self) -> None:
        """Показать избранное (FR-09)."""
        self._view_mode = VIEW_FAVORITES
        self.model.set_recipes(self.context.recipes.favorites())

    def show_trash(self) -> None:
        """Показать корзину (FR-08)."""
        self._view_mode = VIEW_TRASH
        self.model.set_recipes(self.context.recipes.trash())

    def refresh_current_view(self) -> None:
        """Обновить текущий режим просмотра."""
        if self._view_mode == VIEW_FAVORITES:
            self.show_favorites()
        elif self._view_mode == VIEW_TRASH:
            self.show_trash()
        else:
            self.show_all()

    # --- действия над рецептами --------------------------------------------

    def move_to_trash(self, recipe: Recipe) -> None:
        """Удалить рецепт в корзину и обновить список (FR-08)."""
        if recipe.id is None:
            raise ValueError("У рецепта отсутствует идентификатор")
        self.context.recipes.move_to_trash(recipe.id)
        self.refresh_current_view()

    def confirm_delete(self, recipe: Recipe) -> bool:
        """Спросить подтверждение и переместить рецепт в корзину (FR-08)."""
        answer = QMessageBox.question(
            self, "Удаление рецепта", f"Переместить «{recipe.title}» в корзину?"
        )
        if answer != QMessageBox.StandardButton.Yes:
            return False
        self.move_to_trash(recipe)
        return True

    def delete_selected(self) -> bool:
        """Удалить выбранный рецепт в корзину (FR-08)."""
        recipe = self.selected_recipe()
        if recipe is None:
            return False
        return self.confirm_delete(recipe)

    def restore(self, recipe: Recipe) -> None:
        """Восстановить рецепт из корзины (FR-08)."""
        if recipe.id is None:
            raise ValueError("У рецепта отсутствует идентификатор")
        self.context.recipes.restore(recipe.id)
        self.refresh_current_view()

    def restore_selected(self) -> bool:
        """Восстановить выбранный рецепт (FR-08)."""
        recipe = self.selected_recipe()
        if recipe is None:
            return False
        self.restore(recipe)
        return True

    def purge(self, recipe: Recipe) -> None:
        """Окончательно удалить рецепт из корзины (FR-08)."""
        if recipe.id is None:
            raise ValueError("У рецепта отсутствует идентификатор")
        self.context.recipes.purge(recipe.id)
        self.refresh_current_view()

    def confirm_purge(self, recipe: Recipe) -> bool:
        """Спросить подтверждение и удалить рецепт безвозвратно (FR-08)."""
        answer = QMessageBox.question(
            self, "Удаление навсегда", f"Удалить «{recipe.title}» безвозвратно?"
        )
        if answer != QMessageBox.StandardButton.Yes:
            return False
        self.purge(recipe)
        return True

    def purge_selected(self) -> bool:
        """Удалить выбранный рецепт безвозвратно (FR-08)."""
        recipe = self.selected_recipe()
        if recipe is None:
            return False
        return self.confirm_purge(recipe)

    def toggle_favorite(self, recipe: Recipe) -> None:
        """Переключить отметку «Избранное» (FR-09)."""
        if recipe.id is None:
            raise ValueError("У рецепта отсутствует идентификатор")
        self.context.recipes.set_favorite(recipe.id, not recipe.is_favorite)
        self.refresh_current_view()

    def toggle_favorite_selected(self) -> bool:
        """Переключить «Избранное» у выбранного рецепта (FR-09)."""
        recipe = self.selected_recipe()
        if recipe is None:
            return False
        self.toggle_favorite(recipe)
        return True

    def attach_photo(self, recipe: Recipe, source: str | Path) -> str:
        """Привязать фотографию к рецепту (FR-13)."""
        if recipe.id is None:
            raise ValueError("У рецепта отсутствует идентификатор")
        name = self.context.photos.attach(recipe.id, source)
        self.refresh_current_view()
        return name

    # --- импорт и экспорт ---------------------------------------------------

    def import_recipes(
        self, path: str | Path, strategy: DuplicateStrategy = DuplicateStrategy.COPY
    ) -> ImportSummary:
        """Импортировать рецепты из файла (FR-11)."""
        text = Path(path).read_text(encoding="utf-8")
        summary = self.context.transfers.import_text(text, strategy)
        self.refresh_current_view()
        return summary

    def export_recipes(self, path: str | Path) -> None:
        """Экспортировать рецепты в файл (FR-12)."""
        Path(path).write_text(self.context.transfers.export_all(), encoding="utf-8")

    def show_error(self, title: str, message: str) -> None:
        """Показать сообщение об ошибке."""
        QMessageBox.critical(self, title, message)

    def import_from_file(
        self, path: str | Path, strategy: DuplicateStrategy = DuplicateStrategy.COPY
    ) -> ImportSummary | None:
        """Импортировать, показав сообщение при ошибке (FR-11)."""
        try:
            return self.import_recipes(path, strategy)
        except (SchemaVersionError, json.JSONDecodeError, OSError, KeyError) as error:
            self.show_error("Ошибка импорта", f"Импорт отклонён: {error}")
            return None

    def export_to_file(self, path: str | Path) -> bool:
        """Экспортировать, показав сообщение при ошибке (FR-12)."""
        try:
            self.export_recipes(path)
        except OSError as error:
            self.show_error("Ошибка экспорта", str(error))
            return False
        return True

    def import_via_dialog(self) -> None:
        """Выбрать файл и импортировать (FR-11)."""
        path, _ = QFileDialog.getOpenFileName(self, "Импорт рецептов", "", "JSON (*.json)")
        if not path:
            return
        dialog = ImportStrategyDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        summary = self.import_from_file(path, dialog.strategy())
        if summary is not None:
            QMessageBox.information(
                self,
                "Импорт завершён",
                f"Добавлено: {summary.added}, обновлено: {summary.updated}, "
                f"пропущено: {summary.skipped}.",
            )

    def export_via_dialog(self) -> None:
        """Выбрать файл и экспортировать (FR-12)."""
        path, _ = QFileDialog.getSaveFileName(self, "Экспорт рецептов", "", "JSON (*.json)")
        if path:
            self.export_to_file(path)
