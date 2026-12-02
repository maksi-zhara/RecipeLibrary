"""Тесты контроллера редактора рецепта (FR-02, FR-07)."""

from unittest.mock import MagicMock

import pytest

from recipelib.application.recipe_service import RecipeValidationError
from recipelib.domain.recipe import Ingredient, Recipe
from recipelib.ui.recipe_editor import AUTOSAVE_INTERVAL_MS, RecipeEditorController


def make_recipe(**overrides: object) -> Recipe:
    base: dict[str, object] = {
        "title": "Борщ",
        "ingredients": [Ingredient(name="Свёкла", amount=200, unit="г")],
        "steps": ["Нарезать"],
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


class TestHistory:
    def test_edit_changes_recipe(self, controller: RecipeEditorController) -> None:
        controller.edit(make_recipe(title="Щи"))
        assert controller.recipe.title == "Щи"

    def test_undo_restores_previous(self, controller: RecipeEditorController) -> None:
        controller.edit(make_recipe(title="Щи"))
        assert controller.undo().title == "Борщ"

    def test_redo_reapplies(self, controller: RecipeEditorController) -> None:
        controller.edit(make_recipe(title="Щи"))
        controller.undo()
        assert controller.redo().title == "Щи"

    def test_can_undo_flags(self, controller: RecipeEditorController) -> None:
        assert controller.can_undo is False
        controller.edit(make_recipe(title="Щи"))
        assert controller.can_undo is True
        assert controller.can_redo is False


class TestValidation:
    def test_no_errors_for_valid(self, controller: RecipeEditorController) -> None:
        assert controller.errors() == []

    def test_errors_for_invalid(self, controller: RecipeEditorController) -> None:
        controller.edit(make_recipe(title=""))
        assert {error.field for error in controller.errors()} == {"title"}


class TestSave:
    def test_valid_save_creates(self, service: MagicMock, drafts: MagicMock) -> None:
        service.create.return_value = 11
        controller = RecipeEditorController(service, drafts, make_recipe())
        assert controller.save() == 11
        service.create.assert_called_once()

    def test_save_clears_draft(self, service: MagicMock, drafts: MagicMock) -> None:
        service.create.return_value = 1
        controller = RecipeEditorController(service, drafts, make_recipe())
        controller.save()
        drafts.clear.assert_called_once()

    def test_existing_recipe_is_updated(self, service: MagicMock, drafts: MagicMock) -> None:
        controller = RecipeEditorController(service, drafts, make_recipe(id=5))
        assert controller.save() == 5
        service.update.assert_called_once()
        assert service.update.call_args.args[0] == 5

    def test_invalid_save_raises(self, service: MagicMock, drafts: MagicMock) -> None:
        controller = RecipeEditorController(service, drafts, make_recipe())
        controller.edit(make_recipe(steps=[]))
        with pytest.raises(RecipeValidationError):
            controller.save()
        service.create.assert_not_called()

    def test_save_after_create_updates_same_id(self, service: MagicMock, drafts: MagicMock) -> None:
        service.create.return_value = 7
        controller = RecipeEditorController(service, drafts, make_recipe())
        controller.save()
        controller.save()
        assert service.update.call_args.args[0] == 7


class TestPhoto:
    def test_attach_requires_saved_recipe(self, service: MagicMock, drafts: MagicMock) -> None:
        photos = MagicMock()
        controller = RecipeEditorController(service, drafts, make_recipe(), photos=photos)
        with pytest.raises(RuntimeError, match="сохранённому"):
            controller.attach_photo("/tmp/p.jpg")

    def test_attach_updates_recipe(self, service: MagicMock, drafts: MagicMock) -> None:
        service.create.return_value = 7
        photos = MagicMock()
        photos.attach.return_value = "7.jpg"
        controller = RecipeEditorController(service, drafts, make_recipe(), photos=photos)
        controller.save()
        assert controller.attach_photo("/tmp/p.jpg") == "7.jpg"
        assert controller.recipe.photo_path == "7.jpg"

    def test_remove_photo_clears_path(self, service: MagicMock, drafts: MagicMock) -> None:
        service.create.return_value = 7
        photos = MagicMock()
        controller = RecipeEditorController(
            service, drafts, make_recipe(photo_path="7.jpg"), photos=photos
        )
        controller.save()
        controller.remove_photo()
        photos.remove.assert_called_once_with(7)
        assert controller.recipe.photo_path is None

    def test_without_photo_service(self, service: MagicMock, drafts: MagicMock) -> None:
        controller = RecipeEditorController(service, drafts, make_recipe())
        with pytest.raises(RuntimeError):
            controller.attach_photo("/tmp/p.jpg")
        controller.remove_photo()


class TestAutosave:
    def test_default_interval(self, controller: RecipeEditorController) -> None:
        assert controller.autosave_interval_ms == AUTOSAVE_INTERVAL_MS == 30_000

    def test_save_draft_delegates(
        self, controller: RecipeEditorController, drafts: MagicMock
    ) -> None:
        controller.save_draft()
        drafts.save.assert_called_once()

    def test_timer_triggers_draft(self, service: MagicMock, drafts: MagicMock, qtbot) -> None:  # type: ignore[no-untyped-def]
        controller = RecipeEditorController(service, drafts, make_recipe(), autosave_interval_ms=10)
        with qtbot.waitSignal(controller.draft_saved, timeout=1000):
            controller.start_autosave()
        drafts.save.assert_called()
