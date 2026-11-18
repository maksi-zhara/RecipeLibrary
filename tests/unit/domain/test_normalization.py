"""Тесты нормализации строк и подстрочного поиска (FR-04).

Слой domain — чистый: ни Qt, ни sqlite3 здесь не участвуют.
"""

import pytest
from hypothesis import given
from hypothesis import strategies as st

from recipelib.domain.normalization import contains, normalize


class TestNormalize:
    def test_latin_lowercased(self) -> None:
        assert normalize("Borscht") == "borscht"

    def test_cyrillic_lowercased(self) -> None:
        assert normalize("Борщ") == "борщ"

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("Свёкла", "свекла"),
            ("свЁкла", "свекла"),
            ("Ёлка", "елка"),
        ],
    )
    def test_yo_normalized_to_e(self, raw: str, expected: str) -> None:
        assert normalize(raw) == expected

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("сыр-тофу", "сыр тофу"),
            ("сыр - тофу", "сыр тофу"),
        ],
    )
    def test_hyphen_becomes_space(self, raw: str, expected: str) -> None:
        assert normalize(raw) == expected

    def test_whitespace_collapsed_and_trimmed(self) -> None:
        assert normalize("  сыр   тофу ") == "сыр тофу"

    def test_empty_string_stays_empty(self) -> None:
        assert normalize("") == ""

    @given(st.text())
    def test_idempotent(self, value: str) -> None:
        once = normalize(value)
        assert normalize(once) == once

    @given(st.text())
    def test_never_raises_on_arbitrary_unicode(self, value: str) -> None:
        assert isinstance(normalize(value), str)


class TestContains:
    def test_query_yo_matches_e(self) -> None:
        assert contains("Свёкла", "свекла") is True

    def test_query_hyphen_matches_space(self) -> None:
        assert contains("сыр-тофу", "сыр тофу") is True

    def test_case_insensitive(self) -> None:
        assert contains("БОРЩ", "борщ") is True

    def test_substring_match(self) -> None:
        assert contains("борщ украинский", "украин") is True

    def test_empty_query_matches_everything(self) -> None:
        assert contains("что угодно", "") is True

    def test_no_match(self) -> None:
        assert contains("борщ", "суп") is False
