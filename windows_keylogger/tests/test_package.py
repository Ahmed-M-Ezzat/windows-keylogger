"""Packaging and import-hygiene tests for the ``keylogger`` package."""

import subprocess
import sys
import tomllib
from pathlib import Path

import windows_keylogger

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_version_is_exposed():
    assert windows_keylogger.__version__ == "1.0.0"


def test_the_package_imports_under_its_new_name():
    import windows_keylogger

    assert windows_keylogger.__version__ == "1.0.0"


def test_pyproject_declares_console_script():
    data = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert data["project"]["scripts"]["keylogger-monitor"] == "keylogger.cli:main"


def test_pyproject_declares_runtime_dependencies():
    data = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert data["project"]["dependencies"] == [
        "pynput>=1.7,<2.0",
        "pystray>=0.19,<1.0",
        "Pillow>=10.0",
    ]


def test_importing_package_does_not_import_pynput():
    code = "import sys, windows_keylogger; print('pynput' in sys.modules)"
    result = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        check=True,
        cwd=PROJECT_ROOT,
    )
    assert result.stdout.strip() == "False"
