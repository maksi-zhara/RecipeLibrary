"""Сборка приложения: подключение хранилища и создание сервисов.

Единая точка композиции: здесь SQLite-реализации подставляются в сценарии.
"""

from dataclasses import dataclass
from pathlib import Path

from recipelib.application.draft_service import DraftService
from recipelib.application.photo_service import PhotoService
from recipelib.application.recipe_service import RecipeService
from recipelib.application.transfer_service import TransferService
from recipelib.infrastructure.database import Database
from recipelib.infrastructure.draft_repository import SqliteDraftRepository
from recipelib.infrastructure.photo_storage import PhotoStorage
from recipelib.infrastructure.recipe_repository import RecipeRepository
from recipelib.ui.paths import database_path, photos_directory


@dataclass
class AppContext:
    """Собранные зависимости приложения."""

    database: Database
    recipes: RecipeService
    drafts: DraftService
    transfers: TransferService
    photos: PhotoService

    def close(self) -> None:
        """Закрыть ресурсы."""
        self.database.close()


def build_context(data_directory: str | Path) -> AppContext:
    """Открыть базу, применить миграции и собрать сервисы."""
    directory = Path(data_directory)
    database = Database(database_path(directory))
    connection = database.connect()
    database.migrate()
    recipe_repository = RecipeRepository(connection)
    return AppContext(
        database=database,
        recipes=RecipeService(recipe_repository),
        drafts=DraftService(SqliteDraftRepository(connection)),
        transfers=TransferService(recipe_repository),
        photos=PhotoService(recipe_repository, PhotoStorage(photos_directory(directory))),
    )
