"""Tests that keep the documentation in step with the code.

The README and the example configuration are part of the deliverable, so the
things they promise are asserted here rather than only checked by hand.
"""

from pathlib import Path

from windows_keylogger.cli import build_parser
from windows_keylogger.config import Config

PROJECT_ROOT = Path(__file__).resolve().parents[2]

README = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")

#: The README with its line wrapping collapsed, so that a phrase can be
#: matched regardless of where the prose happens to wrap.
README_FLAT = " ".join(README.lower().split())


def test_example_config_matches_the_documented_defaults():
    config = Config.load(PROJECT_ROOT / "config.example.json")
    assert config == Config()


def test_example_config_parses_as_json():
    import json

    data = json.loads(
        (PROJECT_ROOT / "config.example.json").read_text(encoding="utf-8")
    )
    assert set(data) == {
        "log_file",
        "log_format",
        "log_mouse_movement",
        "max_bytes",
        "max_backups",
        "hotkey",
        "flush_interval",
    }


def test_readme_documents_every_command_line_flag():
    parser = build_parser()
    flags = {
        option
        for action in parser._actions
        for option in action.option_strings
        if option.startswith("--") and action.dest != "help"
    }
    assert flags
    for flag in flags:
        assert flag in README, f"{flag} is not documented in the README"


def test_readme_does_not_offer_the_removed_flags():
    """The README may explain their absence, but must not offer them."""
    assert "--no-tray" in README
    assert "no `--no-tray`" in README
    assert "no `--no-console`" in README


def test_readme_leads_with_the_consent_notice():
    assert "Consent and legal notice" in README
    assert "password" in README.lower()
    assert "authorized" in README.lower()


def test_readme_documents_the_absence_of_network_and_concealment_features():
    assert "no network access" in README_FLAT
    assert "does not hide from task manager" in README_FLAT


def test_readme_documents_how_to_detect_the_tool():
    assert "How to detect this tool" in README


def test_readme_documents_the_new_names():
    assert "windows-keylogger" in README
    assert "windows_keylogger" in README
    assert "Windows Keylogger" in README


def runtime_modules():
    """Return the package's runtime modules, tests excluded."""
    package = PROJECT_ROOT / "windows_keylogger"
    return sorted(
        path.name
        for path in package.glob("*.py")
        if path.name not in {"__init__.py", "__main__.py"}
    )


#: The number words the README may use for the module count.
NUMBER_WORDS = {
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
    "twenty": 20,
}


def test_readme_states_the_right_module_count():
    """The README's module count must match the package.

    The count is derived from the package rather than pinned to a literal,
    so adding a module requires one edit — the README — rather than a
    coordinated edit of the README and this test.
    """
    package = PROJECT_ROOT / "windows_keylogger"
    count = len(list(package.glob("*.py")))
    assert count >= 1
    stated = {
        value
        for word, value in NUMBER_WORDS.items()
        if f"{word} small modules" in README_FLAT
    }
    assert stated == {count}, (
        f"the README states {sorted(stated)} modules, but the package has {count}"
    )


def test_readme_documents_every_runtime_module():
    """A new module cannot be added without being documented.

    The README promises that reading its modules in order explains the
    whole recorder. That promise is only true while the module list is
    complete — `hotkey.py` and `icon.py` were live runtime modules the
    README never mentioned.

    Each module must have its own ``### `module.py``` subsection, not
    merely be named somewhere: a passing mention in unrelated prose is
    not the documentation the README promises.
    """
    modules = runtime_modules()
    assert modules
    for module in modules:
        heading = f"### `{module}`"
        assert heading in README, f"{module} has no section in the README"


def test_readme_explains_how_the_code_works():
    assert "How the code works" in README


def test_readme_documents_the_version_flag():
    assert "--version" in README
