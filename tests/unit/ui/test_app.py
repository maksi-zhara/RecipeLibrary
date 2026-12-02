"""Тесты точки входа приложения."""

from pathlib import Path
from unittest.mock import MagicMock, patch

from recipelib.ui.app import run
from recipelib.ui.single_instance import SingleInstance


def fake_connection() -> MagicMock:
    connection = MagicMock()
    connection.execute.return_value.fetchone.return_value = None
    connection.execute.return_value.fetchall.return_value = []
    return connection


def test_run_returns_exit_code(tmp_path: Path, qapp) -> None:  # type: ignore[no-untyped-def]
    application = MagicMock()
    application.exec.return_value = 0
    with patch("recipelib.infrastructure.database.sqlite3.connect", return_value=fake_connection()):
        assert run(application, tmp_path) == 0


def test_second_instance_is_refused(tmp_path: Path, qapp, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr("recipelib.ui.app.QMessageBox.warning", lambda *args, **kwargs: None)
    holder = SingleInstance(tmp_path / "app.lock")
    assert holder.acquire() is True
    try:
        application = MagicMock()
        assert run(application, tmp_path) == 1
        application.exec.assert_not_called()
    finally:
        holder.release()
