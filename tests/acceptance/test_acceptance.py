"""Приёмочные тесты по таблице трассировки (п.7 ТЗ).

Используются настоящие компоненты (реальный SQLite во временном каталоге,
реальные сервисы) — так проверяется система целиком, а не отдельные моки.
"""

import json
from datetime import datetime
from pathlib import Path

import pytest

from recipelib.application.recipe_service import RecipeValidationError
from recipelib.domain.import_export import SchemaVersionError, export_json
from recipelib.domain.recipe import Ingredient, Recipe
from recipelib.domain.scaling import scale_recipe
from recipelib.domain.sorting import SortKey
from recipelib.infrastructure.storage_monitor import should_warn
from recipelib.ui.bootstrap import AppContext, build_context
from recipelib.ui.main_window import MainWindow
from recipelib.ui.paths import photos_directory
from recipelib.ui.recipe_editor import RecipeEditorController
from recipelib.ui.recipe_list_model import RecipeListModel, RecipeRole
from recipelib.ui.recipe_list_view import NOT_FOUND_MESSAGE

pytestmark = pytest.mark.acceptance

JPEG = b"\xff\xd8\xff\xe0" + b"data"


def make_recipe(title: str = "Борщ", **overrides: object) -> Recipe:
    base: dict[str, object] = {
        "title": title,
        "ingredients": [Ingredient(name="Свёкла", amount=200, unit="г")],
        "steps": ["Нарезать", "Варить"],
        "category": "Супы",
        "added_at": datetime(2024, 1, 1),
    }
    base.update(overrides)
    return Recipe(**base)  # type: ignore[arg-type]


@pytest.fixture
def context(tmp_path: Path):  # type: ignore[no-untyped-def]
    ctx = build_context(tmp_path)
    yield ctx
    ctx.close()


def titles(recipes: list[Recipe]) -> list[str]:
    return [recipe.title for recipe in recipes]


class TestFR01:
    def test_new_recipe_appears_in_list(self, context: AppContext) -> None:
        context.recipes.create(make_recipe("Борщ"))
        assert titles(context.recipes.list_all()) == ["Борщ"]


class TestFR02:
    def test_empty_title_blocks_save(self, context: AppContext) -> None:
        with pytest.raises(RecipeValidationError):
            context.recipes.create(make_recipe(""))
        assert context.recipes.list_all() == []


class TestFR03:
    def test_list_shows_title_category_time_and_photo(
        self, context: AppContext, tmp_path: Path
    ) -> None:
        recipe_id = context.recipes.create(make_recipe("Борщ", cooking_time=40))
        source = tmp_path / "photo.jpg"
        source.write_bytes(JPEG)
        context.photos.attach(recipe_id, source)
        model = RecipeListModel(context.recipes.list_all())
        assert model.data(model.index(0), RecipeRole.TITLE) == "Борщ"
        assert model.data(model.index(0), RecipeRole.CATEGORY) == "Супы"
        assert model.data(model.index(0), RecipeRole.COOKING_TIME) == 40
        assert model.data(model.index(0), RecipeRole.PHOTO_PATH) == "1.jpg"


class TestFR04:
    def test_search_ignores_case_and_yo(self, context: AppContext) -> None:
        context.recipes.create(make_recipe("Свёкла"))
        assert titles(context.recipes.search(query="свекла")) == ["Свёкла"]

    def test_no_match_message(self, context: AppContext) -> None:
        assert context.recipes.search(query="пицца") == []
        assert NOT_FOUND_MESSAGE == "Ничего не найдено"


class TestFR05:
    def test_two_categories_shown_together(self, context: AppContext) -> None:
        context.recipes.create(make_recipe("Борщ", category="Супы"))
        context.recipes.create(make_recipe("Цезарь", category="Салаты"))
        context.recipes.create(make_recipe("Компот", category="Напитки"))
        result = context.recipes.search(categories=["Супы", "Салаты"])
        assert set(titles(result)) == {"Борщ", "Цезарь"}

    def test_filter_kept_with_query(self, context: AppContext) -> None:
        context.recipes.create(make_recipe("Борщ", category="Супы"))
        context.recipes.create(make_recipe("Щи", category="Супы"))
        result = context.recipes.search(categories=["Супы"], query="борщ")
        assert titles(result) == ["Борщ"]


class TestFR06:
    def test_equal_keys_ordered_by_title_ascending(self, context: AppContext) -> None:
        same = datetime(2024, 1, 1)
        context.recipes.create(make_recipe("Яблоко", added_at=same))
        context.recipes.create(make_recipe("Борщ", added_at=same))
        result = context.recipes.search(sort_key=SortKey.ADDED_AT, descending=True)
        assert titles(result) == ["Борщ", "Яблоко"]


class TestFR07:
    def test_undo_restores_previous_value(self, context: AppContext) -> None:
        controller = RecipeEditorController(context.recipes, context.drafts, make_recipe("Борщ"))
        controller.edit(make_recipe("Щи"))
        assert controller.undo().title == "Борщ"

    def test_draft_can_be_restored_after_restart(self, context: AppContext, tmp_path: Path) -> None:
        controller = RecipeEditorController(context.recipes, context.drafts, make_recipe("Борщ"))
        controller.save_draft()
        context.close()

        reopened = build_context(tmp_path)
        try:
            assert reopened.drafts.has_draft() is True
            restored = reopened.drafts.load()
            assert restored is not None
            assert restored.title == "Борщ"
        finally:
            reopened.close()


class TestFR08:
    def test_deleted_recipe_moves_to_trash(self, context: AppContext) -> None:
        recipe_id = context.recipes.create(make_recipe("Борщ"))
        context.recipes.move_to_trash(recipe_id)
        assert context.recipes.list_all() == []
        assert titles(context.recipes.trash()) == ["Борщ"]

    def test_restore_from_trash(self, context: AppContext) -> None:
        recipe_id = context.recipes.create(make_recipe("Борщ"))
        context.recipes.move_to_trash(recipe_id)
        context.recipes.restore(recipe_id)
        assert titles(context.recipes.list_all()) == ["Борщ"]


class TestFR09:
    def test_favorite_appears_in_favorites(self, context: AppContext) -> None:
        recipe_id = context.recipes.create(make_recipe("Борщ"))
        context.recipes.set_favorite(recipe_id, True)
        assert titles(context.recipes.favorites()) == ["Борщ"]


class TestFR10:
    def test_grams_double_with_servings(self) -> None:
        recipe = make_recipe(servings=4)
        scaled = scale_recipe(recipe, 8)
        assert scaled.ingredients[0].amount == 400

    def test_pieces_not_below_one(self) -> None:
        recipe = make_recipe(
            servings=4, ingredients=[Ingredient(name="Яйцо", amount=1, unit="шт.")]
        )
        assert scale_recipe(recipe, 1).ingredients[0].amount == 1


class TestFR11:
    def test_incompatible_major_rejected(self, context: AppContext) -> None:
        bad = json.dumps({"schema_version": "2.0", "recipes": []})
        with pytest.raises(SchemaVersionError):
            context.transfers.import_text(bad)

    def test_duplicate_creates_copy(self, context: AppContext) -> None:
        context.recipes.create(make_recipe("Борщ"))
        summary = context.transfers.import_text(export_json([make_recipe("Борщ")]))
        assert summary.added == 1
        assert set(titles(context.recipes.list_all())) == {"Борщ", "Борщ (копия)"}

    def test_bad_version_is_reported_to_user(
        self,
        tmp_path: Path,
        qtbot,
        monkeypatch,  # type: ignore[no-untyped-def]
    ) -> None:
        context = build_context(tmp_path)
        try:
            window = MainWindow(context)
            qtbot.addWidget(window)
            shown: list[str] = []
            monkeypatch.setattr(
                "recipelib.ui.main_window.QMessageBox.critical",
                lambda *args: shown.append(args[2]),
            )
            bad = tmp_path / "bad.json"
            bad.write_text('{"schema_version": "2.0", "recipes": []}', encoding="utf-8")
            assert window.import_from_file(bad) is None
            assert shown
            assert "2.0" in shown[0]
        finally:
            context.close()


class TestFR12:
    def test_export_contains_version_and_fields(self, context: AppContext) -> None:
        context.recipes.create(make_recipe("Борщ", tags=["суп"], category="Супы"))
        data = json.loads(context.transfers.export_all())
        assert data["schema_version"]
        recipe = data["recipes"][0]
        assert recipe["tags"] == ["суп"]
        assert recipe["category"] == "Супы"


class TestFR13:
    def test_jpeg_photo_is_accepted_and_stored(self, context: AppContext, tmp_path: Path) -> None:
        recipe_id = context.recipes.create(make_recipe("Борщ"))
        source = tmp_path / "photo.jpg"
        source.write_bytes(JPEG)
        name = context.photos.attach(recipe_id, source)
        assert (photos_directory(tmp_path) / name).is_file()
        stored = context.recipes.get(recipe_id)
        assert stored is not None
        assert stored.photo_path == name

    def test_recipe_without_photo_has_no_path(self, context: AppContext) -> None:
        recipe_id = context.recipes.create(make_recipe("Борщ"))
        stored = context.recipes.get(recipe_id)
        assert stored is not None
        assert stored.photo_path is None


class TestNFR03:
    def test_warning_at_ninety_percent(self, tmp_path: Path) -> None:
        (tmp_path / "data.bin").write_bytes(b"x" * 90)
        assert should_warn(tmp_path, limit_bytes=100) is True
