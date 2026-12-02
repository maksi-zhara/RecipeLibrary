"""Тесты разбора и форматирования полей формы."""

import pytest

from recipelib.ui.editor_fields import (
    format_amount,
    format_steps,
    format_tags,
    parse_amount,
    parse_optional_int,
    parse_steps,
    parse_tags,
)


class TestAmount:
    def test_empty_means_to_taste(self) -> None:
        assert parse_amount("") is None

    def test_to_taste_text(self) -> None:
        assert parse_amount("по вкусу") is None

    def test_number(self) -> None:
        assert parse_amount("200") == 200

    def test_fraction(self) -> None:
        assert parse_amount("1.5") == 1.5

    def test_invalid_raises(self) -> None:
        with pytest.raises(ValueError, match="много"):
            parse_amount("много")

    def test_format_none(self) -> None:
        assert format_amount(None) == "по вкусу"

    def test_format_integer(self) -> None:
        assert format_amount(200.0) == "200"

    def test_format_fraction(self) -> None:
        assert format_amount(1.5) == "1.5"

    def test_round_trip(self) -> None:
        assert parse_amount(format_amount(2.5)) == 2.5


class TestOptionalInt:
    def test_empty(self) -> None:
        assert parse_optional_int("") is None

    def test_number(self) -> None:
        assert parse_optional_int("40") == 40

    def test_invalid_raises(self) -> None:
        with pytest.raises(ValueError, match="долго"):
            parse_optional_int("долго")


class TestTags:
    def test_parses_and_trims(self) -> None:
        assert parse_tags("суп, свёкла , ") == ["суп", "свёкла"]

    def test_empty(self) -> None:
        assert parse_tags("") == []

    def test_format(self) -> None:
        assert format_tags(["суп", "свёкла"]) == "суп, свёкла"

    def test_round_trip(self) -> None:
        assert parse_tags(format_tags(["а", "б"])) == ["а", "б"]


class TestSteps:
    def test_parses_lines(self) -> None:
        assert parse_steps("Нарезать\n\nВарить\n") == ["Нарезать", "Варить"]

    def test_format(self) -> None:
        assert format_steps(["a", "b"]) == "a\nb"

    def test_round_trip(self) -> None:
        assert parse_steps(format_steps(["a", "b"])) == ["a", "b"]
