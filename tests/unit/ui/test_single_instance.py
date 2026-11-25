"""Тесты режима одного экземпляра (п.3 ТЗ)."""

from pathlib import Path

from recipelib.ui.single_instance import SingleInstance


def test_first_instance_acquires_lock(tmp_path: Path) -> None:
    instance = SingleInstance(tmp_path / "app.lock")
    assert instance.acquire() is True


def test_second_instance_is_rejected(tmp_path: Path) -> None:
    first = SingleInstance(tmp_path / "app.lock")
    second = SingleInstance(tmp_path / "app.lock")
    assert first.acquire() is True
    assert second.acquire() is False


def test_lock_is_reusable_after_release(tmp_path: Path) -> None:
    first = SingleInstance(tmp_path / "app.lock")
    first.acquire()
    first.release()
    assert SingleInstance(tmp_path / "app.lock").acquire() is True
