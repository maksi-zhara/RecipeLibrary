"""Тесты сервиса импорта/экспорта (FR-11, FR-12)."""

import json
from unittest.mock import MagicMock

import pytest

from recipelib.application.transfer_service import TransferService
from recipelib.domain.import_export import DuplicateStrategy, SchemaVersionError, export_json
from recipelib.domain.recipe import Ingredient, Recipe


def make_recipe(title: str = "Борщ", **overrides: object) -> Recipe:
    base: dict[str, object] = {
        "title": title,
        "ingredients": [Ingredient(name="Свёкла", amount=200, unit="г")],
        "steps": ["Нарезать"],
        "category": "Супы",
    }
    base.update(overrides)
    return Recipe(**base)  # type: ignore[arg-type]


def payload(*recipes: Recipe) -> str:
    return export_json(list(recipes))


class TestExport:
    def test_contains_schema_version_and_recipes(self) -> None:
        repository = MagicMock()
        repository.list_all.return_value = [make_recipe()]
        data = json.loads(TransferService(repository).export_all())
        assert data["schema_version"]
        assert data["recipes"][0]["title"] == "Борщ"


class TestImportNew:
    def test_adds_new_recipe(self) -> None:
        repository = MagicMock()
        repository.list_all.return_value = []
        summary = TransferService(repository).import_text(payload(make_recipe()))
        assert summary.added == 1
        repository.add.assert_called_once()

    def test_summary_counts(self) -> None:
        repository = MagicMock()
        repository.list_all.return_value = []
        summary = TransferService(repository).import_text(
            payload(make_recipe("A"), make_recipe("B"))
        )
        assert (summary.added, summary.updated, summary.skipped) == (2, 0, 0)


class TestImportDuplicates:
    def test_skip(self) -> None:
        repository = MagicMock()
        repository.list_all.return_value = [make_recipe(id=1)]
        summary = TransferService(repository).import_text(
            payload(make_recipe()), DuplicateStrategy.SKIP
        )
        assert summary.skipped == 1
        repository.add.assert_not_called()
        repository.update.assert_not_called()

    def test_update(self) -> None:
        repository = MagicMock()
        repository.list_all.return_value = [make_recipe(id=5, note="старое")]
        summary = TransferService(repository).import_text(
            payload(make_recipe(note="новое")), DuplicateStrategy.UPDATE
        )
        assert summary.updated == 1
        assert repository.update.call_args.args[0] == 5

    def test_copy_appends_suffix(self) -> None:
        repository = MagicMock()
        repository.list_all.return_value = [make_recipe(id=1)]
        summary = TransferService(repository).import_text(
            payload(make_recipe()), DuplicateStrategy.COPY
        )
        assert summary.added == 1
        assert repository.add.call_args.args[0].title == "Борщ (копия)"

    def test_copy_twice_within_one_import(self) -> None:
        repository = MagicMock()
        repository.list_all.return_value = [make_recipe(id=1)]
        TransferService(repository).import_text(
            payload(make_recipe(), make_recipe()), DuplicateStrategy.COPY
        )
        titles = [call.args[0].title for call in repository.add.call_args_list]
        assert titles == ["Борщ (копия)", "Борщ (копия 2)"]


class TestVersionCheck:
    def test_incompatible_version_is_rejected(self) -> None:
        repository = MagicMock()
        repository.list_all.return_value = []
        bad = json.dumps({"schema_version": "9.0", "recipes": []})
        with pytest.raises(SchemaVersionError):
            TransferService(repository).import_text(bad)
