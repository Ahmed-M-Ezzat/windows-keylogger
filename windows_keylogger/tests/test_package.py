"""Packaging and import-hygiene tests for the ``keylogger`` package."""

import subprocess
import sys
import tomllib
from pathlib import Path

import windows_keylogger

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_version_is_exposed():
    assert windows_keylogger.__version__ == "1.0.2"


def test_the_package_imports_under_its_new_name():
    import windows_keylogger

    assert windows_keylogger.__version__ == "1.0.2"


def test_pyproject_declares_the_distribution_name():
    data = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert data["project"]["name"] == "windows-keylogger"


def test_pyproject_declares_console_script():
    data = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert (
        data["project"]["scripts"]["windows-keylogger"] == "windows_keylogger.cli:main"
    )


def test_pyproject_ships_the_background_launcher():
    """The launcher must reach the installed environment, not just the clone.

    ``setuptools`` ``package-data`` can only carry files *inside* a package
    directory, and the launcher deliberately lives at the repository root,
    so ``script-files`` is the only mechanism that ships it. The wheel
    carries it as ``<dist>.data/scripts/run_background.pyw`` and pip
    installs it into the environment's ``Scripts/`` directory.
    """
    data = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert data["tool"]["setuptools"]["script-files"] == ["run_background.pyw"]
    assert (PROJECT_ROOT / "run_background.pyw").is_file()


def test_the_launcher_is_placed_where_a_double_click_works():
    """The launcher must live at the repository root, and nowhere else.

    Python puts the *script's own directory* on ``sys.path[0]``. A launcher
    inside ``windows_keylogger/`` therefore resolves
    ``import windows_keylogger`` against a directory that contains no such
    package, and fails with ``ModuleNotFoundError`` unless the package
    happens to be pip-installed — an accident, not a design.

    Running the launcher from an unrelated working directory exercises that
    path resolution directly: ``sys.path[0]`` is the launcher's own
    directory, so it must find the package sitting next to it.
    """
    launcher = PROJECT_ROOT / "run_background.pyw"
    assert launcher.is_file()
    assert not (PROJECT_ROOT / "windows_keylogger" / "run_background.pyw").exists()

    result = subprocess.run(
        [sys.executable, str(launcher), "--version"],
        capture_output=True,
        text=True,
        cwd=PROJECT_ROOT.parent,
    )
    assert result.returncode == 0, result.stderr
    assert "windows-keylogger" in result.stdout


def test_the_version_is_declared_only_once():
    """The version lives in the package; pyproject reads it from there."""
    data = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert "version" not in data["project"]
    assert data["project"]["dynamic"] == ["version"]
    assert data["tool"]["setuptools"]["dynamic"]["version"] == {
        "attr": "windows_keylogger.__version__"
    }


def test_pyproject_declares_the_licence_and_its_file():
    data = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert data["project"]["license"] == "MIT"
    assert data["project"]["license-files"] == ["LICENSE"]


def test_no_licence_classifier_survives_the_licence_expression():
    """PEP 639: a licence expression and a licence classifier conflict.

    setuptools >= 77 refuses to build a project that declares both, so the
    build fails in CI while every unit test still passes.
    """
    data = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert isinstance(data["project"]["license"], str)
    classifiers = data["project"].get("classifiers", [])
    assert not [c for c in classifiers if c.startswith("License ::")], (
        "the licence classifier is superseded by the licence expression"
    )


def test_build_requires_a_setuptools_that_understands_pep639():
    data = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert data["build-system"]["requires"] == ["setuptools>=77"]


def test_the_build_extra_can_check_the_metadata_the_build_produces():
    """The checker must understand the metadata version setuptools emits.

    A PEP 639 licence expression makes setuptools write Metadata-Version
    2.4.  ``twine`` only learned to read 2.4 in its 6.0 release, so an
    older twine rejects a perfectly good build with "Metadata is missing
    required fields: Name, Version" — the failure is in the checker, not
    in the distribution.
    """
    data = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    twine = next(
        requirement
        for requirement in data["project"]["optional-dependencies"]["build"]
        if requirement.startswith("twine")
    )
    assert twine == "twine>=6.0,<8.0"


def test_pyproject_points_at_the_repository():
    data = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    urls = data["project"]["urls"]
    assert urls["Repository"] == "https://github.com/Ahmed-M-Ezzat/windows-keylogger"
    assert urls["Issues"] == "https://github.com/Ahmed-M-Ezzat/windows-keylogger/issues"


def test_pyproject_declares_the_python_version_it_is_tested_against():
    """The classifiers must name every supported Python version.

    The project is tested against Python 3.14, so the metadata says so.
    """
    data = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    classifiers = data["project"]["classifiers"]
    for minor in (11, 12, 13, 14):
        assert f"Programming Language :: Python :: 3.{minor}" in classifiers


def test_pyproject_declares_runtime_dependencies():
    data = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert data["project"]["dependencies"] == [
        "pynput>=1.7,<2.0",
        "pystray>=0.19,<1.0",
        "Pillow>=10.0",
    ]


def test_the_linter_ignores_the_design_documents():
    """The prose documents must not be part of the lint target.

    Ruff 0.17 started formatting the Python blocks embedded in Markdown. The
    design documents quote code from earlier revisions of this project, so a
    routine lint upgrade would reformat them and fail ``ruff format --check``
    in CI — a failure in the documentation, not in the software.
    """
    data = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert "docs" in data["tool"]["ruff"]["extend-exclude"]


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
