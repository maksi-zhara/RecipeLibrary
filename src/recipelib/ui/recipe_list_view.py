"""Виджет списка рецептов: поиск, фильтр по категориям, сортировка (FR-03…FR-06)."""

from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListView,
    QVBoxLayout,
    QWidget,
)

from recipelib.domain.sorting import SortKey
from recipelib.ui.editor_fields import parse_tags
from recipelib.ui.filters import CategoryFilter
from recipelib.ui.recipe_list_controller import RecipeListController
from recipelib.ui.recipe_list_model import RecipeListModel

SORT_OPTIONS: tuple[tuple[str, SortKey, bool], ...] = (
    ("Дата добавления (сначала новые)", SortKey.ADDED_AT, True),
    ("Дата добавления (сначала старые)", SortKey.ADDED_AT, False),
    ("Название (А→Я)", SortKey.TITLE, False),
    ("Название (Я→А)", SortKey.TITLE, True),
    ("Время приготовления (по возрастанию)", SortKey.COOKING_TIME, False),
    ("Время приготовления (по убыванию)", SortKey.COOKING_TIME, True),
)

NOT_FOUND_MESSAGE = "Ничего не найдено"


class RecipeListView(QWidget):
    """Панель со списком рецептов и элементами управления."""

    def __init__(
        self,
        controller: RecipeListController,
        model: RecipeListModel,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.controller = controller
        self.search = QLineEdit()
        self.search.setPlaceholderText("Поиск по названию, ингредиентам и тегам")
        self.categories = CategoryFilter()
        self.tags_edit = QLineEdit()
        self.tags_edit.setPlaceholderText("Теги (через запятую)")
        self.sort = QComboBox()
        for label, _key, _descending in SORT_OPTIONS:
            self.sort.addItem(label)
        self.list = QListView()
        self.list.setModel(model)
        self.empty_label = QLabel(NOT_FOUND_MESSAGE)

        controls = QHBoxLayout()
        controls.addWidget(self.search)
        controls.addWidget(self.tags_edit)
        controls.addWidget(self.sort)

        layout = QVBoxLayout(self)
        layout.addLayout(controls)
        layout.addWidget(self.categories)
        layout.addWidget(self.empty_label)
        layout.addWidget(self.list)

        self.search.textChanged.connect(controller.set_query)
        self.tags_edit.textChanged.connect(self._apply_tags)
        self.categories.selection_changed.connect(controller.set_categories)
        self.sort.currentIndexChanged.connect(self._apply_sort)
        model.modelReset.connect(self._update_empty_state)
        self._update_empty_state()

    def _update_empty_state(self) -> None:
        self.empty_label.setVisible(self.list.model().rowCount() == 0)

    def _apply_tags(self, text: str) -> None:
        self.controller.set_tags(parse_tags(text))

    def _apply_sort(self, index: int) -> None:
        _label, key, descending = SORT_OPTIONS[index]
        self.controller.set_sort(key, descending)
