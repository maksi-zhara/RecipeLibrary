"""Тесты масштабирования интерфейса (NFR-07)."""

from recipelib.ui.appearance import (
    MAX_SCALE_PERCENT,
    MIN_SCALE_PERCENT,
    apply_font_scale,
    clamp_scale,
    scaled_point_size,
)


def test_scale_limits() -> None:
    assert clamp_scale(50) == MIN_SCALE_PERCENT
    assert clamp_scale(500) == MAX_SCALE_PERCENT
    assert clamp_scale(150) == 150


def test_point_size_at_100_and_200() -> None:
    assert scaled_point_size(10, 100) == 10
    assert scaled_point_size(10, 200) == 20


def test_point_size_in_between() -> None:
    assert scaled_point_size(10, 150) == 15


def test_point_size_is_at_least_one() -> None:
    assert scaled_point_size(0, 100) == 1


def test_apply_font_scale_changes_application_font(qapp) -> None:  # type: ignore[no-untyped-def]
    apply_font_scale(qapp, 200, base=10)
    assert qapp.font().pointSize() == 20
    apply_font_scale(qapp, 100, base=10)
    assert qapp.font().pointSize() == 10
