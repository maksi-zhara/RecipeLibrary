"""Импорт и экспорт коллекции рецептов (FR-11, FR-12).

Экспорт отдаёт все рецепты (включая теги и категории) в JSON с полем версии
формата. Импорт проверяет совместимость версии и разрешает дубликаты названий
по выбранной стратегии.
"""

from dataclasses import dataclass, replace

from recipelib.application.ports import RecipeRepository
from recipelib.domain.import_export import (
    DuplicateStrategy,
    export_json,
    import_json,
    unique_copy_title,
)
from recipelib.domain.normalization import normalize


@dataclass(frozen=True)
class ImportSummary:
    """Сколько рецептов добавлено, обновлено и пропущено при импорте."""

    added: int = 0
    updated: int = 0
    skipped: int = 0


class TransferService:
    """Экспорт и импорт коллекции."""

    def __init__(self, repository: RecipeRepository) -> None:
        self._repository = repository

    def export_all(self) -> str:
        """Сериализовать всю коллекцию в JSON (FR-12)."""
        return export_json(self._repository.list_all())

    def import_text(
        self,
        text: str,
        strategy: DuplicateStrategy = DuplicateStrategy.COPY,
    ) -> ImportSummary:
        """Импортировать рецепты из JSON, разрешив дубликаты (FR-11)."""
        incoming = import_json(text)
        existing_by_title = {
            normalize(recipe.title): recipe for recipe in self._repository.list_all()
        }
        known_titles = set(existing_by_title)

        added = updated = skipped = 0
        for recipe in incoming:
            key = normalize(recipe.title)
            current = existing_by_title.get(key)
            if current is None:
                self._repository.add(recipe)
                existing_by_title[key] = recipe
                known_titles.add(key)
                added += 1
            elif strategy is DuplicateStrategy.SKIP:
                skipped += 1
            elif strategy is DuplicateStrategy.UPDATE:
                if current.id is None:
                    raise RuntimeError("У существующего рецепта отсутствует идентификатор")
                self._repository.update(current.id, recipe)
                updated += 1
            else:  # DuplicateStrategy.COPY
                copy_title = unique_copy_title(recipe.title, known_titles)
                self._repository.add(replace(recipe, title=copy_title))
                known_titles.add(normalize(copy_title))
                added += 1

        return ImportSummary(added=added, updated=updated, skipped=skipped)
