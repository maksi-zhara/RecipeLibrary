"""Главное окно приложения."""

from pathlib import Path

from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QMainWindow,
    QMessageBox,
    QWidget,
)

from recipelib.application.transfer_service import ImportSummary
from recipelib.domain.import_export import DuplicateStrategy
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


def empty_recipe() -> Recipe:
    """Пустой рецепт для создания нового."""
    return Recipe(title="", ingredients=[], steps=[])


class MainWindow(QMainWindow):
    """Окно со списком рецептов, меню и действиями."""

    def __init__(self, context: AppContext, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.context = context
        self.setWindowTitle(WINDOW_TITLE)
        self.model = RecipeListModel()
        self.controller = RecipeListController(context.recipes, self.model)
        self.view = RecipeListView(self.controller, self.model)
        self.view.list.setItemDelegate(ThumbnailDelegate(context.photos.storage))
        self.setCentralWidget(self.view)
        self._scale = MIN_SCALE_PERCENT
        self._build_menu()
        self._build_shortcuts()
        self.show_all()

    def _build_menu(self) -> None:
        file_menu = self.menuBar().addMenu("Файл")
        self.new_action = file_menu.addAction("Новый рецепт…", self.new_recipe)
        self.new_action.setShortcut(QKeySequence.StandardKey.New)
        self.import_action = file_menu.addAction("Импорт…", self.import_via_dialog)
        self.import_action.setShortcut(QKeySequence.StandardKey.Open)
        self.export_action = file_menu.addAction("Экспорт…", self.export_via_dialog)
        self.export_action.setShortcut(QKeySequence.StandardKey.Save)

        view_menu = self.menuBar().addMenu("Вид")
        view_menu.addAction("Все рецепты", self.show_all)
        self.favorites_action = view_menu.addAction("Избранное", self.show_favorites)
        self.favorites_action.setShortcut("Ctrl+I")
        self.trash_action = view_menu.addAction("Корзина", self.show_trash)
        self.trash_action.setShortcut("Ctrl+T")
        self.zoom_in_action = view_menu.addAction("Увеличить шрифт", self.zoom_in)
        self.zoom_in_action.setShortcut(QKeySequence.StandardKey.ZoomIn)
        self.zoom_out_action = view_menu.addAction("Уменьшить шрифт", self.zoom_out)
        self.zoom_out_action.setShortcut(QKeySequence.StandardKey.ZoomOut)

    def _build_shortcuts(self) -> None:
        self.delete_shortcut = QShortcut(QKeySequence.StandardKey.Delete, self)
        self.delete_shortcut.activated.connect(self.delete_selected)

    @property
    def scale(self) -> int:
        """Текущий масштаб шрифта в процентах."""
        return self._scale

    def set_scale(self, percent: int) -> None:
        """Задать масштаб шрифта (100–200 %)."""
        self._scale = clamp_scale(percent)
        application = QApplication.instance()
        if isinstance(application, QApplication):
            apply_font_scale(application, self._scale)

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

    def open_editor(self, recipe: Recipe) -> RecipeEditorDialog:
        """Открыть диалог редактора; после сохранения обновить список."""
        controller = RecipeEditorController(
            self.context.recipes, self.context.drafts, recipe, photos=self.context.photos
        )
        dialog = RecipeEditorDialog(controller, self)
        dialog.accepted.connect(self.controller.refresh)
        dialog.open()
        return dialog

    def new_recipe(self) -> RecipeEditorDialog:
        """Открыть редактор для нового рецепта (FR-01)."""
        return self.open_editor(empty_recipe())

    def edit_recipe(self, recipe: Recipe) -> RecipeEditorDialog:
        """Открыть редактор существующего рецепта (FR-07)."""
        return self.open_editor(recipe)

    def selected_recipe(self) -> Recipe | None:
        """Рецепт, выбранный в списке."""
        index = self.view.list.currentIndex()
        if not index.isValid():
            return None
        return self.model.recipe_at(index.row())

    def delete_selected(self) -> bool:
        """Удалить выбранный рецепт в корзину (FR-08)."""
        recipe = self.selected_recipe()
        if recipe is None:
            return False
        return self.confirm_delete(recipe)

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

    def show_all(self) -> None:
        """Показать все рецепты (FR-03)."""
        self.controller.refresh()

    def show_favorites(self) -> None:
        """Показать избранное (FR-09)."""
        self.model.set_recipes(self.context.recipes.favorites())

    def show_trash(self) -> None:
        """Показать корзину (FR-08)."""
        self.model.set_recipes(self.context.recipes.trash())

    def move_to_trash(self, recipe: Recipe) -> None:
        """Удалить рецепт в корзину и обновить список (FR-08)."""
        if recipe.id is None:
            raise ValueError("У рецепта отсутствует идентификатор")
        self.context.recipes.move_to_trash(recipe.id)
        self.controller.refresh()

    def confirm_delete(self, recipe: Recipe) -> bool:
        """Спросить подтверждение и переместить рецепт в корзину (FR-08)."""
        answer = QMessageBox.question(
            self, "Удаление рецепта", f"Переместить «{recipe.title}» в корзину?"
        )
        if answer != QMessageBox.StandardButton.Yes:
            return False
        self.move_to_trash(recipe)
        return True

    def purge(self, recipe: Recipe) -> None:
        """Окончательно удалить рецепт из корзины (FR-08)."""
        if recipe.id is None:
            raise ValueError("У рецепта отсутствует идентификатор")
        self.context.recipes.purge(recipe.id)
        self.show_trash()

    def confirm_purge(self, recipe: Recipe) -> bool:
        """Спросить подтверждение и удалить рецепт безвозвратно (FR-08)."""
        answer = QMessageBox.question(
            self, "Удаление навсегда", f"Удалить «{recipe.title}» безвозвратно?"
        )
        if answer != QMessageBox.StandardButton.Yes:
            return False
        self.purge(recipe)
        return True

    def restore(self, recipe: Recipe) -> None:
        """Восстановить рецепт из корзины (FR-08)."""
        if recipe.id is None:
            raise ValueError("У рецепта отсутствует идентификатор")
        self.context.recipes.restore(recipe.id)
        self.show_trash()

    def toggle_favorite(self, recipe: Recipe) -> None:
        """Переключить отметку «Избранное» (FR-09)."""
        if recipe.id is None:
            raise ValueError("У рецепта отсутствует идентификатор")
        self.context.recipes.set_favorite(recipe.id, not recipe.is_favorite)
        self.controller.refresh()

    def attach_photo(self, recipe: Recipe, source: str | Path) -> str:
        """Привязать фотографию к рецепту (FR-13)."""
        if recipe.id is None:
            raise ValueError("У рецепта отсутствует идентификатор")
        name = self.context.photos.attach(recipe.id, source)
        self.controller.refresh()
        return name

    def import_recipes(
        self, path: str | Path, strategy: DuplicateStrategy = DuplicateStrategy.COPY
    ) -> ImportSummary:
        """Импортировать рецепты из файла (FR-11)."""
        text = Path(path).read_text(encoding="utf-8")
        summary = self.context.transfers.import_text(text, strategy)
        self.controller.refresh()
        return summary

    def export_recipes(self, path: str | Path) -> None:
        """Экспортировать рецепты в файл (FR-12)."""
        Path(path).write_text(self.context.transfers.export_all(), encoding="utf-8")

    def import_via_dialog(self) -> None:
        """Выбрать файл и импортировать (FR-11)."""
        path, _ = QFileDialog.getOpenFileName(self, "Импорт рецептов", "", "JSON (*.json)")
        if not path:
            return
        dialog = ImportStrategyDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        self.import_recipes(path, dialog.strategy())

    def export_via_dialog(self) -> None:
        """Выбрать файл и экспортировать (FR-12)."""
        path, _ = QFileDialog.getSaveFileName(self, "Экспорт рецептов", "", "JSON (*.json)")
        if path:
            self.export_recipes(path)
