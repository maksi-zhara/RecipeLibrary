"""Тесты сборки контекста приложения (мокируется sqlite3)."""

from pathlib import Path
from unittest.mock import MagicMock, patch

from recipelib.application.draft_service import DraftService
from recipelib.application.photo_service import PhotoService
from recipelib.application.recipe_service import RecipeService
from recipelib.application.transfer_service import TransferService
from recipelib.ui.bootstrap import build_context
from recipelib.ui.paths import database_path


def test_opens_database_at_expected_path(tmp_path: Path) -> None:
    with patch(
        "recipelib.infrastructure.database.sqlite3.connect", return_value=MagicMock()
    ) as connect:
        build_context(tmp_path)
    connect.assert_called_once_with(str(database_path(tmp_path)))


def test_wires_all_services(tmp_path: Path) -> None:
    with patch("recipelib.infrastructure.database.sqlite3.connect", return_value=MagicMock()):
        context = build_context(tmp_path)
    assert isinstance(context.recipes, RecipeService)
    assert isinstance(context.drafts, DraftService)
    assert isinstance(context.transfers, TransferService)
    assert isinstance(context.photos, PhotoService)


def test_close_closes_database(tmp_path: Path) -> None:
    connection = MagicMock()
    with patch("recipelib.infrastructure.database.sqlite3.connect", return_value=connection):
        context = build_context(tmp_path)
    context.close()
    connection.close.assert_called_once()
