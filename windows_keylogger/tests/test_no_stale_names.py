"""No file in the repository may still refer to the old names.

A stale reference is invisible to the test suite and fatal to a peer: a
README that tells them to run `python -m keylogger`, or a launcher that
imports a package that no longer exists, fails only after they have
installed it and trusted it.

The patterns below match the old name only where it is used as an
*identifier* — a module path, a command, a directory, a tray title. The
plain English word is allowed to appear in prose and in package keywords,
because "keylogger" is what a reader searches for; what must not survive is
anything that would make the software point at the old package.
"""

import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

#: Files that legitimately contain the word: generated output, the ignore
#: rules, and this test.
ALLOWED = {
    ".gitignore",
    "windows_keylogger/tests/test_no_stale_names.py",
    # The CI build check asserts that the wheel does *not* contain the old
    # package directory, so the old name appears there on purpose.
    ".github/workflows/ci.yml",
}

#: The design documents are the historical record of the rename: they state
#: the old name in order to say what it became. Rewriting them would make
#: them false, so they are exempt from the sweep.
ALLOWED_TREES = ("docs/design/",)

#: Directories that hold scratch state rather than repository content.
SKIPPED_DIRECTORIES = {
    ".git",
    ".pytest_cache",
    ".ruff_cache",
    ".serena",
    ".superpowers",
    ".remember",
    "build",
    "dist",
}

#: The old name used as an identifier. The lowercase patterns match the old
#: module, command and directory names; the title-case patterns match the
#: old tray title and default log folder. Each one is anchored so that the
#: *new* names — `windows_keylogger`, `windows-keylogger`,
#: `WindowsKeylogger`, `Windows Keylogger` — never match.
STALE = (
    # A command: `python -m keylogger`, `pythonw -m keylogger`.
    re.compile(r"\b(?:python|pythonw)\s+-m\s+keylogger\b"),
    # An import: `from keylogger import ...`, `import keylogger`.
    re.compile(r"\b(?:from|import)\s+keylogger\b"),
    # A module path: `keylogger.cli`, `keylogger.writer`.
    re.compile(r"(?<![\w.-])keylogger\.[a-z_]"),
    # A directory: `keylogger/tests`, `share/keylogger/`.
    re.compile(r"(?<![\w.-])keylogger/"),
    # The old console script: `keylogger-monitor`.
    re.compile(r"(?<![\w.-])keylogger-monitor\b"),
    # The old tray titles: `Keylogger - capturing`.
    re.compile(r"(?<!Windows )\bKeylogger\s+[-–]\s"),
    # The old default log directory: `...\Keylogger\keylog.log`.
    re.compile(r"(?<!Windows)\\Keylogger\\"),
    # The old document title: a line that is only the old name.
    re.compile(r"(?m)^#\s+Keylogger\s*$"),
)


def _text_files():
    for path in PROJECT_ROOT.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(PROJECT_ROOT).as_posix()
        if relative.split("/")[0] in SKIPPED_DIRECTORIES:
            continue
        if relative.startswith(ALLOWED_TREES):
            continue
        if relative in ALLOWED or relative.endswith((".pyc", ".log")):
            continue
        if relative == ".pytest-out.txt":
            continue
        yield relative, path


def test_no_file_still_uses_the_old_package_name():
    offenders = []
    for relative, path in _text_files():
        try:
            content = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for number, line in enumerate(content.splitlines(), start=1):
            if any(pattern.search(line) for pattern in STALE):
                offenders.append(f"{relative}:{number}: {line.strip()}")
    assert not offenders, "stale references to the old name:\n" + "\n".join(offenders)


def test_the_background_launcher_imports_the_renamed_package():
    launcher = (PROJECT_ROOT / "run_background.pyw").read_text(encoding="utf-8")
    assert "from windows_keylogger.cli import main" in launcher


def test_the_background_launcher_lives_at_the_repository_root():
    """A launcher inside the package cannot import the package.

    Python puts the *script's own directory* on ``sys.path[0]``, so a
    launcher inside ``windows_keylogger/`` resolves ``import
    windows_keylogger`` against a directory that contains no such package.
    It works today only because the package happens to be pip-installed.
    At the repository root, ``sys.path[0]`` holds the package directory.
    """
    assert (PROJECT_ROOT / "run_background.pyw").is_file()
    assert not (PROJECT_ROOT / "windows_keylogger" / "run_background.pyw").exists()
