"""Enforces the project's no-network anti-goal.

This tool records input and does nothing else with it. A keylogger that can
reach the network is a different and much more dangerous artifact, so the
property is enforced mechanically rather than by convention: every
first-party module is parsed and checked for forbidden imports.
"""

import ast
from pathlib import Path

import pytest

PACKAGE_ROOT = Path(__file__).resolve().parent.parent

FORBIDDEN_MODULES = {
    "socket",
    "ssl",
    "urllib",
    "http",
    "requests",
    "ftplib",
    "smtplib",
    "asyncio",
    "subprocess",
}


def first_party_modules():
    """Return every first-party module in the package, tests excluded."""
    candidates = list(PACKAGE_ROOT.rglob("*.py")) + list(PACKAGE_ROOT.rglob("*.pyw"))
    return [
        path
        for path in candidates
        if "tests" not in path.relative_to(PACKAGE_ROOT).parts
        and "__pycache__" not in path.parts
    ]


def parse_source(source: str, filename: str = "<source>") -> set[str]:
    """Return the top-level module names a chunk of source imports."""
    tree = ast.parse(source, filename=filename)
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module:
                imported.add(node.module.split(".")[0])
    return imported


def imported_modules(path: Path) -> set[str]:
    """Return the top-level module names a file imports."""
    return parse_source(path.read_text(encoding="utf-8"), filename=str(path))


def test_the_package_is_not_empty():
    """Guard against the scan silently finding nothing to check."""
    assert len(first_party_modules()) >= 8


def test_the_scanner_detects_a_forbidden_import():
    """Prove the scanner is not vacuously passing."""
    source = "import socket\nimport os\n"
    assert parse_source(source) & FORBIDDEN_MODULES == {"socket"}


def test_the_scanner_detects_a_forbidden_from_import():
    source = "from urllib.request import urlopen\n"
    assert parse_source(source) & FORBIDDEN_MODULES == {"urllib"}


def test_the_scanner_detects_a_forbidden_dotted_import():
    source = "import http.client\n"
    assert parse_source(source) & FORBIDDEN_MODULES == {"http"}


def test_the_scanner_ignores_relative_imports():
    source = "from . import sibling\nfrom .events import Event\n"
    assert not (parse_source(source) & FORBIDDEN_MODULES)


@pytest.mark.parametrize("path", first_party_modules(), ids=lambda p: p.name)
def test_module_imports_no_forbidden_module(path):
    forbidden = imported_modules(path) & FORBIDDEN_MODULES
    assert not forbidden, (
        f"{path.name} imports forbidden module(s): {sorted(forbidden)}"
    )


@pytest.mark.parametrize("path", first_party_modules(), ids=lambda p: p.name)
def test_module_constructs_no_shell_command(path):
    """No module may hand a string to a shell."""
    source = path.read_text(encoding="utf-8")
    for sink in ("os.system", "os.popen", "commands.getoutput"):
        assert f"{sink}(" not in source, f"{path.name} calls {sink}"
