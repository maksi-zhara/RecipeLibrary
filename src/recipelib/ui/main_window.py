"""Главное окно приложения."""

from PySide6.QtWidgets import QMainWindow, QWidget

from recipelib.ui.bootstrap import AppContext
from recipelib.ui.recipe_list_controller import RecipeListController
from recipelib.ui.recipe_list_model import RecipeListModel
from recipelib.ui.recipe_list_view import RecipeListView

WINDOW_TITLE = "Библиотека рецептов"


class MainWindow(QMainWindow):
    """Окно со списком рецептов и элементами управления."""

    def __init__(self, context: AppContext, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.context = context
        self.setWindowTitle(WINDOW_TITLE)
        self.model = RecipeListModel()
        self.controller = RecipeListController(context.recipes, self.model)
        self.view = RecipeListView(self.controller, self.model)
        self.setCentralWidget(self.view)
        self.controller.refresh()
