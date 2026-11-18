"""Валидация рецепта (FR-02, п.4.1 ТЗ).

``validate`` возвращает список нарушений; пустой список означает, что рецепт
корректен. Проверяются все поля, а не только первое нарушение.
"""

from dataclasses import dataclass

from recipelib.domain.recipe import CATEGORIES, UNITS, Ingredient, Recipe

TITLE_MAX = 100
INGREDIENT_NAME_MAX = 100
TAGS_MAX = 10
NOTE_MAX = 1000
SERVINGS_MIN = 1
SERVINGS_MAX = 100


@dataclass(frozen=True)
class ValidationError:
    """Одно нарушение: имя поля и сообщение для пользователя."""

    field: str
    message: str


def validate(recipe: Recipe) -> list[ValidationError]:
    """Проверить рецепт и вернуть список нарушений (пустой — если всё верно)."""
    errors: list[ValidationError] = []
    _check_title(recipe, errors)
    _check_ingredients(recipe, errors)
    _check_steps(recipe, errors)
    _check_tags(recipe, errors)
    _check_servings(recipe, errors)
    _check_cooking_time(recipe, errors)
    _check_note(recipe, errors)
    _check_category(recipe, errors)
    return errors


def _check_title(recipe: Recipe, errors: list[ValidationError]) -> None:
    if not recipe.title.strip():
        errors.append(ValidationError("title", "Название не может быть пустым"))
    elif len(recipe.title) > TITLE_MAX:
        errors.append(ValidationError("title", f"Название длиннее {TITLE_MAX} символов"))


def _check_ingredients(recipe: Recipe, errors: list[ValidationError]) -> None:
    if not recipe.ingredients:
        errors.append(ValidationError("ingredients", "Нужен хотя бы один ингредиент"))
        return
    for ingredient in recipe.ingredients:
        _check_ingredient(ingredient, errors)


def _check_ingredient(ingredient: Ingredient, errors: list[ValidationError]) -> None:
    if not ingredient.name.strip():
        errors.append(ValidationError("ingredients", "Название ингредиента не может быть пустым"))
    elif len(ingredient.name) > INGREDIENT_NAME_MAX:
        errors.append(
            ValidationError("ingredients", f"Название ингредиента длиннее {INGREDIENT_NAME_MAX}")
        )
    if ingredient.amount is not None and ingredient.amount < 0:
        errors.append(ValidationError("ingredients", "Количество не может быть отрицательным"))
    if ingredient.unit not in UNITS:
        errors.append(
            ValidationError("ingredients", f"Неизвестная единица измерения: {ingredient.unit}")
        )


def _check_steps(recipe: Recipe, errors: list[ValidationError]) -> None:
    if not recipe.steps:
        errors.append(ValidationError("steps", "Нужен хотя бы один шаг приготовления"))


def _check_tags(recipe: Recipe, errors: list[ValidationError]) -> None:
    if len(recipe.tags) > TAGS_MAX:
        errors.append(ValidationError("tags", f"Не более {TAGS_MAX} тегов"))


def _check_servings(recipe: Recipe, errors: list[ValidationError]) -> None:
    if not SERVINGS_MIN <= recipe.servings <= SERVINGS_MAX:
        errors.append(
            ValidationError(
                "servings", f"Число порций должно быть от {SERVINGS_MIN} до {SERVINGS_MAX}"
            )
        )


def _check_cooking_time(recipe: Recipe, errors: list[ValidationError]) -> None:
    if recipe.cooking_time is not None and recipe.cooking_time < 0:
        errors.append(
            ValidationError("cooking_time", "Время приготовления не может быть отрицательным")
        )


def _check_note(recipe: Recipe, errors: list[ValidationError]) -> None:
    if recipe.note is not None and len(recipe.note) > NOTE_MAX:
        errors.append(ValidationError("note", f"Заметка длиннее {NOTE_MAX} символов"))


def _check_category(recipe: Recipe, errors: list[ValidationError]) -> None:
    if recipe.category not in CATEGORIES:
        errors.append(ValidationError("category", f"Неизвестная категория: {recipe.category}"))
