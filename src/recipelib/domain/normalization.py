"""Нормализация строк для поиска (FR-04).

Правила приведения к сравнимому виду:
- регистр не учитывается;
- «ё»/«Ё» трактуются как «е»;
- дефис трактуется как пробел;
- последовательности пробельных символов схлопываются, края обрезаются.

Нормализация идемпотентна: ``normalize(normalize(s)) == normalize(s)``.
"""

import re

_WHITESPACE = re.compile(r"\s+")


def normalize(text: str) -> str:
    """Привести строку к виду, пригодному для сравнения при поиске."""
    lowered = text.lower().replace("ё", "е")
    spaced = lowered.replace("-", " ")
    return _WHITESPACE.sub(" ", spaced).strip()


def contains(haystack: str, needle: str) -> bool:
    """Проверить, содержит ли ``haystack`` подстроку ``needle`` по правилам FR-04.

    Пустой запрос совпадает с чем угодно.
    """
    return normalize(needle) in normalize(haystack)
