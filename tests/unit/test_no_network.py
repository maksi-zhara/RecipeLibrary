"""Проверка отсутствия сетевого обмена (NFR-05).

Приложение работает офлайн и не собирает телеметрию: в исходном коде не должно
быть импортов сетевых модулей.
"""

import ast
from collections.abc import Iterator
from pathlib import Path

FORBIDDEN_MODULES = frozenset(
    {
        "socket",
        "ssl",
        "requests",
        "urllib",
        "http",
        "ftplib",
        "smtplib",
        "telnetlib",
        "xmlrpc",
        "asyncio",
    }
)

SRC_DIR = Path(__file__).resolve().parents[2] / "src"


def imported_modules(path: Path) -> Iterator[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name.split(".")[0]
        elif isinstance(node, ast.ImportFrom) and node.module:
            yield node.module.split(".")[0]


def test_no_network_modules_are_imported() -> None:
    offenders = [
        (path, module)
        for path in SRC_DIR.rglob("*.py")
        for module in imported_modules(path)
        if module in FORBIDDEN_MODULES
    ]
    assert offenders == []
