# Библиотека рецептов

Настольное приложение для ведения личной коллекции кулинарных рецептов.
Требования: `docs/Requirements.pdf` (v4.0).

## Стек

- Python 3.12/3.13, PySide6 (Qt 6)
- SQLite (WAL) для данных, файловый каталог для фотографий
- Тесты: pytest, pytest-qt, hypothesis, freezegun
- uv для зависимостей, ruff + mypy для качества
- PyInstaller для сборки Windows `.exe`

## Разработка

```bash
uv sync                 # установить зависимости
uv run pytest           # прогнать тесты
uv run ruff check .     # линтер
uv run mypy             # проверка типов
uv run recipelib        # запустить приложение
```

## Тесты

- `tests/unit/` — чистая логика и контроллеры (моки Qt/БД);
- `tests/integration/` — SQLite, файловая система, производительность;
- `tests/acceptance/` — приёмочные тесты по таблице трассировки (п.7 ТЗ).

```bash
uv run pytest -m "not perf"        # без тяжёлых тестов производительности
uv run pytest -m acceptance        # только приёмочные
```

## Структура

```
src/recipelib/
  domain/          # чистая бизнес-логика (без UI и БД)
  application/     # сценарии использования (порты + сервисы)
  infrastructure/  # SQLite, файлы, миграции
  ui/              # PySide6 (модели, контроллеры, окна)
tests/
  unit/ integration/ acceptance/
```

## Сборка и CI

- `Dockerfile` — окружение для headless-тестов (Qt offscreen).
- `.github/workflows/ci.yml`:
  - `test` — линтер, типы и тесты на Linux;
  - `build-windows` — сборка `.exe` через PyInstaller на Windows и выгрузка артефакта.

Кросс-компиляция PyInstaller невозможна, поэтому Windows-артефакт собирается
на Windows-раннере CI.
