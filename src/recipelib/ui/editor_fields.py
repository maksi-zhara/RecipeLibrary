"""Разбор и форматирование полей формы редактора.

Чистые функции без Qt — их удобно тестировать отдельно от виджетов.
"""

TO_TASTE_VALUES = {"по вкусу", "повкусу", "по-вкусу"}


def parse_amount(text: str) -> float | None:
    """Разобрать количество: пусто или «по вкусу» → ``None``."""
    value = text.strip()
    if not value or value.lower() in TO_TASTE_VALUES:
        return None
    return float(value)


def format_amount(amount: float | None) -> str:
    """Отформатировать количество для поля ввода."""
    if amount is None:
        return "по вкусу"
    if amount == int(amount):
        return str(int(amount))
    return str(amount)


def parse_optional_int(text: str) -> int | None:
    """Разобрать необязательное целое: пусто → ``None``."""
    value = text.strip()
    if not value:
        return None
    return int(value)


def parse_tags(text: str) -> list[str]:
    """Разобрать теги, разделённые запятыми (пустые отбрасываются)."""
    return [tag.strip() for tag in text.split(",") if tag.strip()]


def format_tags(tags: list[str]) -> str:
    """Собрать теги в строку через запятую."""
    return ", ".join(tags)


def parse_steps(text: str) -> list[str]:
    """Разобрать шаги: по одному на строку (пустые строки отбрасываются)."""
    return [line.strip() for line in text.splitlines() if line.strip()]


def format_steps(steps: list[str]) -> str:
    """Собрать шаги в текст, по одному на строку."""
    return "\n".join(steps)
