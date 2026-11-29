# Shipping `windows-keylogger` Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn the finished consent-based recorder into a complete public GitHub project named `windows-keylogger` — renamed end-to-end, packaged, CI-checked, documented for peers, and published with a `v1.0.0` release.

**Architecture:** The rename is a mechanical change of the import package, the distribution name, the console command and the user-visible strings; no behaviour changes. Everything else is additive: packaging metadata, a CI and release workflow, repository hygiene files, a rewritten README, and the two deferred code-polish items. The recorder's capture semantics (spec §5.3) are frozen.

**Tech Stack:** Python 3.11+, `pynput`/`pystray`/`Pillow` (unchanged dependencies), `setuptools` ≥ 77, `pytest`, `ruff` (CI only), GitHub Actions on `windows-latest`, GitHub CLI for publication.

**Spec:** `docs/design/specs/2026-11-29-shipping-windows-keylogger-design.md` (approved 2026-11-29). This plan lives at `docs/design/plans/2026-11-29-shipping-windows-keylogger.md`.

## Global Constraints

Every task's requirements implicitly include this section.

- **Names:** import package `windows_keylogger`; distribution `windows-keylogger`; console command `windows-keylogger`; `argparse` `prog="windows-keylogger"`; repository `windows-keylogger`.
- **GitHub owner:** `Ahmed-M-Ezzat`. Repository URL: `https://github.com/Ahmed-M-Ezzat/windows-keylogger`. The name was verified free.
- **Version:** `1.0.0`, declared **once** in `windows_keylogger/__init__.py` as `__version__`; `pyproject.toml` reads it dynamically. No second literal anywhere.
- **Runtime dependencies are unchanged and frozen:** `pynput>=1.7,<2.0`, `pystray>=0.19,<1.0`, `Pillow>=10.0`. `requires-python = ">=3.11"`. `build-system.requires = ["setuptools>=77"]`.
- **No network code.** The existing no-network test (`windows_keylogger/tests/test_no_network.py`) must keep passing; no task may add an import of `socket`, `http`, `urllib`, `requests`, etc. to a first-party module.
- **No concealment features, ever:** no process hiding, no process-name spoofing, no autorun stealth, no antivirus/EDR evasion, no tray-icon suppression. There is no `--no-tray` and no `--no-console`, and no task may add one.
- **Licence:** MIT, `LICENSE` at the repository root, PEP 639 expression `license = "MIT"` with `license-files = ["LICENSE"]`.
- **Names deliberately unchanged:** the log file stays `keylog.log`; the launcher stays `run_background.pyw`.
- **Default log directory:** `%LOCALAPPDATA%\WindowsKeylogger\` on Windows, `~/.local/share/windows-keylogger/` elsewhere.
- **Test command** (this session's pip is blocked, so `pip install -e .` may not work locally; the suite runs from the source tree):
  `python -m pytest windows_keylogger/tests -v`
  In PowerShell, when output is long: `python -m pytest windows_keylogger/tests -v *> .pytest-out.txt; Get-Content .pytest-out.txt -Tail 20`.
- **Commit messages** end with the trailer `Co-Authored-By: Claude Code <noreply@anthropic.com>`.
- **Nothing is published until Task 11.** Creating the repository, pushing, tagging and releasing are outward-facing actions and happen only in Task 11.

## Review Focus

The five failure modes a peer is most likely to hit that the spec implies but no existing test covers. Each is pinned by a test in the task that owns the code.

1. **A stale `keylogger` reference survives the rename** — invisible to the suite, fatal to a peer (a wrong command in the README, an old import in the `.pyw` launcher, a stale path in CI). Pinned in Task 10 by a tree-wide sweep test.
2. **The built wheel does not match the import name** — the distribution installs as `windows-keylogger` but the package inside it is `keylogger`, so `pip install` users get `ModuleNotFoundError`. Pinned in Task 2 by the packaging assertions and in Task 7 by the CI build job's wheel-content check.
3. **`--version` fails without a display, a tray or `pynput`** — a peer on a fresh machine runs `windows-keylogger --version` first and must get output, not a traceback. Pinned in Task 3.
4. **The README's first command fails for a peer copying it verbatim** — the quickstart's `--dry-run` path must exit `0` and print events. Pinned in Task 8 by a CLI test of exactly the documented invocation.
5. **A renamed module is left importing an old name in a path the suite never touches** — e.g. `run_background.pyw`, which the suite cannot import (`.pyw` is not an importable suffix). Pinned in Task 10 by reading that file's text.

---

### Task 1: Rename the import package

**Files:**
- Rename: `keylogger/` → `windows_keylogger/` (via `git mv`)
- Modify: `windows_keylogger/{__init__.py,__main__.py,capture.py,cli.py,config.py,events.py,hotkey.py,icon.py,tray.py,win32_layout.py,writer.py,run_background.pyw}` — import lines only
- Modify: `windows_keylogger/tests/*.py` (10 files) — import lines only
- Modify: `pyproject.toml` — `[tool.setuptools] packages`, `[tool.pytest.ini_options] pythonpath` and `testpaths`
- Test: `windows_keylogger/tests/test_package.py`

**Interfaces:**
- Consumes: nothing (first task).
- Produces: the importable package name `windows_keylogger` with `__version__ = "1.0.0"`, and a suite whose `testpaths` is `windows_keylogger/tests`.

- [ ] **Step 1: Write the failing test**

Add to `keylogger/tests/test_package.py`:

```python
def test_the_package_imports_under_its_new_name():
    import windows_keylogger

    assert windows_keylogger.__version__ == "1.0.0"
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `python -m pytest keylogger/tests/test_package.py::test_the_package_imports_under_its_new_name -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'windows_keylogger'`.

- [ ] **Step 3: Rename the directory and update every import**

Run: `git mv keylogger windows_keylogger`

Then, in every `.py` and `.pyw` file under `windows_keylogger/`, replace the import prefix `keylogger` with `windows_keylogger` — i.e. `from keylogger.X import` → `from windows_keylogger.X import`, `from keylogger import` → `from windows_keylogger import`, `import keylogger` → `import windows_keylogger`. Do **not** change any other occurrence of the word (docstrings and comments that refer to the *tool* keep their prose; the sweep test in Task 10 is the judge of those).

In `pyproject.toml` set:

```toml
[tool.setuptools]
packages = ["windows_keylogger", "windows_keylogger.tests"]

[tool.pytest.ini_options]
pythonpath = ["."]
testpaths = ["windows_keylogger/tests"]
```

- [ ] **Step 4: Run the full suite to verify it passes**

Run: `python -m pytest -v`
Expected: PASS — the same 141 passed / 1 skipped as before the rename (plus the new test: 142 passed / 1 skipped).

- [ ] **Step 5: Commit**

```bash
git add -A
git commit -m "refactor: rename the import package to windows_keylogger"
```

---

### Task 2: Distribution identity, console script and single-source version

**Files:**
- Modify: `pyproject.toml`
- Test: `windows_keylogger/tests/test_package.py`

**Interfaces:**
- Consumes: the import package `windows_keylogger` from Task 1.
- Produces: a distribution named `windows-keylogger` whose console script is `windows-keylogger`, whose version is read from `windows_keylogger.__version__`, and whose `urls` point at `https://github.com/Ahmed-M-Ezzat/windows-keylogger`.

- [ ] **Step 1: Write the failing tests**

Replace the existing `test_pyproject_declares_console_script` and `test_version_is_exposed` in `windows_keylogger/tests/test_package.py` with:

```python
def test_version_is_exposed():
    import windows_keylogger

    assert windows_keylogger.__version__ == "1.0.0"


def test_pyproject_declares_the_distribution_name():
    data = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert data["project"]["name"] == "windows-keylogger"


def test_pyproject_declares_console_script():
    data = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert data["project"]["scripts"]["windows-keylogger"] == "windows_keylogger.cli:main"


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


def test_build_requires_a_setuptools_that_understands_pep639():
    data = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert data["build-system"]["requires"] == ["setuptools>=77"]


def test_pyproject_points_at_the_repository():
    data = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    urls = data["project"]["urls"]
    assert urls["Repository"] == "https://github.com/Ahmed-M-Ezzat/windows-keylogger"
    assert urls["Issues"] == "https://github.com/Ahmed-M-Ezzat/windows-keylogger/issues"
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `python -m pytest windows_keylogger/tests/test_package.py -v`
Expected: FAIL — the distribution is still named `keylogger`, the script is still `keylogger-monitor`, and the version is still a literal.

- [ ] **Step 3: Rewrite the `[project]` table**

In `pyproject.toml`, set the metadata to exactly this (keep the existing `dependencies` list and `requires-python` unchanged):

```toml
[build-system]
requires = ["setuptools>=77"]
build-backend = "setuptools.build_meta"

[project]
name = "windows-keylogger"
dynamic = ["version"]
description = "Consent-based keyboard and mouse activity recorder for Windows, for education."
readme = "README.md"
requires-python = ">=3.11"
license = "MIT"
license-files = ["LICENSE"]
authors = [{ name = "Ahmed M. Ezzat" }]
keywords = ["windows", "keylogger", "keyboard", "mouse", "input-monitoring", "education", "security-education"]
classifiers = [
    "Development Status :: 5 - Production/Stable",
    "Environment :: Win32 (MS Windows)",
    "Intended Audience :: Developers",
    "Intended Audience :: Education",
    "License :: OSI Approved :: MIT License",
    "Operating System :: Microsoft :: Windows :: Windows 10",
    "Operating System :: Microsoft :: Windows :: Windows 11",
    "Programming Language :: Python :: 3.11",
    "Programming Language :: Python :: 3.12",
    "Programming Language :: Python :: 3.13",
    "Topic :: Education",
    "Topic :: Security",
    "Topic :: System :: Monitoring",
]
dependencies = [
    "pynput>=1.7,<2.0",
    "pystray>=0.19,<1.0",
    "Pillow>=10.0",
]

[project.optional-dependencies]
dev = ["pytest>=8.0,<9.0"]
lint = ["ruff==0.14.4"]
build = ["build>=1.2,<2.0", "twine>=5.1,<6.0"]

[project.scripts]
windows-keylogger = "windows_keylogger.cli:main"

[project.urls]
Repository = "https://github.com/Ahmed-M-Ezzat/windows-keylogger"
Issues = "https://github.com/Ahmed-M-Ezzat/windows-keylogger/issues"
"Security policy" = "https://github.com/Ahmed-M-Ezzat/windows-keylogger/blob/main/SECURITY.md"
Changelog = "https://github.com/Ahmed-M-Ezzat/windows-keylogger/blob/main/CHANGELOG.md"

[tool.setuptools]
packages = ["windows_keylogger", "windows_keylogger.tests"]

[tool.setuptools.dynamic]
version = { attr = "windows_keylogger.__version__" }
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `python -m pytest windows_keylogger/tests/test_package.py -v`
Expected: PASS.

- [ ] **Step 5: Run the whole suite**

Run: `python -m pytest -v`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml windows_keylogger/tests/test_package.py
git commit -m "build: publish the distribution as windows-keylogger with a single version source"
```

---

### Task 3: `--version` flag and the renamed command banner

**Files:**
- Modify: `windows_keylogger/cli.py` — `build_parser()` and the `BANNER` constant
- Test: `windows_keylogger/tests/test_cli.py`

**Interfaces:**
- Consumes: `windows_keylogger.__version__` (Task 1) and the console script name `windows-keylogger` (Task 2).
- Produces: `windows-keylogger --version` prints `windows-keylogger 1.0.0` and exits `0` without creating a tray icon; the banner's first line reads `Windows Keylogger - consent-based input recorder`.

- [ ] **Step 1: Write the failing tests**

Add to `windows_keylogger/tests/test_cli.py`:

```python
def test_version_flag_prints_the_version(capsys):
    with pytest.raises(SystemExit) as excinfo:
        main(["--version"])
    assert excinfo.value.code == 0
    assert "windows-keylogger 1.0.0" in capsys.readouterr().out


def test_version_flag_does_not_touch_the_tray():
    """A peer runs --version first, on a machine with no desktop session."""

    def explode(**kwargs):
        raise AssertionError("the tray must not be created for --version")

    with pytest.raises(SystemExit) as excinfo:
        main(["--version"], tray_factory=explode)
    assert excinfo.value.code == 0


def test_the_banner_names_the_project():
    from windows_keylogger.cli import BANNER

    assert BANNER.startswith("Windows Keylogger - consent-based input recorder")
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `python -m pytest windows_keylogger/tests/test_cli.py -v`
Expected: FAIL — `--version` is an unrecognised argument.

- [ ] **Step 3: Implement the flag**

In `windows_keylogger/cli.py`:

1. Import the version: `from windows_keylogger import __version__`.
2. Add to `build_parser()`:

```python
    parser.add_argument(
        "--version",
        action="version",
        version=f"windows-keylogger {__version__}",
    )
```

3. Change `prog="keylogger-monitor"` to `prog="windows-keylogger"`.
4. Change the first line of `BANNER` to `Windows Keylogger - consent-based input recorder` and leave every other line of the banner exactly as it is — the consent warning is not decoration.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `python -m pytest windows_keylogger/tests/test_cli.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add windows_keylogger/cli.py windows_keylogger/tests/test_cli.py
git commit -m "feat: add a --version flag and rename the command banner"
```

---

### Task 4: User-visible names — tray tooltip, icon id, default log directory

**Files:**
- Modify: `windows_keylogger/tray.py` — `create_tray_icon()` and `set_tray_state()`
- Modify: `windows_keylogger/config.py` — `default_log_dir()`
- Test: `windows_keylogger/tests/test_tray.py`, `windows_keylogger/tests/test_config.py`

**Interfaces:**
- Consumes: nothing beyond the renamed package.
- Produces: tray title `Windows Keylogger - capturing` / `Windows Keylogger - paused`, pystray icon id `windows-keylogger`, `default_log_dir()` returning `%LOCALAPPDATA%\WindowsKeylogger` on Windows and `~/.local/share/windows-keylogger` elsewhere.

- [ ] **Step 1: Write the failing tests**

Add to `windows_keylogger/tests/test_tray.py` — a fake `pystray` module installed into `sys.modules`, because `create_tray_icon` imports `pystray` lazily:

```python
class FakePystray:
    """Stands in for the pystray module."""

    class Menu:
        SEPARATOR = object()

        def __init__(self, *items):
            self.items = items

        @staticmethod
        def MenuItem(text, action):
            return (text, action)

    @staticmethod
    def Icon(name, **kwargs):
        return {"name": name, **kwargs}


def test_the_tray_icon_names_the_project(monkeypatch):
    import sys

    from windows_keylogger.tray import create_tray_icon

    monkeypatch.setitem(sys.modules, "pystray", FakePystray)
    icon = create_tray_icon(
        on_toggle=lambda: None,
        on_quit=lambda: None,
        on_open_log=lambda: None,
        on_open_folder=lambda: None,
    )
    assert icon["name"] == "windows-keylogger"
    assert icon["title"] == "Windows Keylogger - capturing"


def test_the_paused_tray_title_names_the_project():
    from windows_keylogger.tray import set_tray_state

    class FakeIcon:
        title = None
        icon = None

        def update_menu(self):
            pass

    fake = FakeIcon()
    set_tray_state(fake, active=False)
    assert fake.title == "Windows Keylogger - paused"
```

Add to `windows_keylogger/tests/test_config.py`:

```python
def test_default_log_dir_is_named_for_the_project(monkeypatch, tmp_path):
    from windows_keylogger.config import default_log_dir

    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(os, "name", "nt")
    assert default_log_dir() == tmp_path / "WindowsKeylogger"


def test_default_log_dir_on_posix_is_named_for_the_project(monkeypatch, tmp_path):
    from windows_keylogger.config import default_log_dir

    monkeypatch.setattr(os, "name", "posix")
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    assert default_log_dir() == tmp_path / ".local" / "share" / "windows-keylogger"
```

(Add `import os` and `from pathlib import Path` to the top of `test_config.py`.)

- [ ] **Step 2: Run the tests to verify they fail**

Run: `python -m pytest windows_keylogger/tests/test_tray.py windows_keylogger/tests/test_config.py -v`
Expected: FAIL — the tooltip still says `Keylogger - capturing` and the directory is still `Keylogger` / `keylogger`.

- [ ] **Step 3: Implement the renames**

In `windows_keylogger/tray.py`, change the `pystray.Icon(...)` call's first argument to `"windows-keylogger"` and its `title=` to `"Windows Keylogger - capturing"`; in `set_tray_state`, change the two titles to `"Windows Keylogger - capturing"` and `"Windows Keylogger - paused"`.

In `windows_keylogger/config.py`, change `default_log_dir()` to return `Path(local_app_data) / "WindowsKeylogger"` and `Path.home() / "AppData" / "Local" / "WindowsKeylogger"` on Windows, and `Path.home() / ".local" / "share" / "windows-keylogger"` elsewhere. The log **file** name stays `keylog.log` — do not touch `resolved_log_file()`.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `python -m pytest windows_keylogger/tests/test_tray.py windows_keylogger/tests/test_config.py -v`
Expected: PASS.

- [ ] **Step 5: Run the whole suite, then commit**

Run: `python -m pytest -v` — Expected: PASS.

```bash
git add windows_keylogger/tray.py windows_keylogger/config.py windows_keylogger/tests/
git commit -m "feat: rename the tray titles and the default log directory"
```

---

### Task 5: Configuration errors that name the offending value

**Files:**
- Modify: `windows_keylogger/config.py` — the `_validate_*` helpers
- Test: `windows_keylogger/tests/test_config.py`

**Interfaces:**
- Consumes: `ConfigError` (unchanged signature).
- Produces: every `ConfigError` message names the setting **and** the rejected value, e.g. `max_bytes must be an integer, got 'nope'` and `max_bytes must be >= 1, got 0`.

- [ ] **Step 1: Write the failing tests**

Add to `windows_keylogger/tests/test_config.py`:

```python
def test_an_integer_error_names_the_offending_value(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"max_bytes": "nope"}))
    with pytest.raises(ConfigError) as excinfo:
        Config.load(path)
    message = str(excinfo.value)
    assert "max_bytes" in message
    assert "nope" in message


def test_a_too_small_integer_error_names_the_offending_value(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"max_bytes": 0}))
    with pytest.raises(ConfigError) as excinfo:
        Config.load(path)
    message = str(excinfo.value)
    assert "max_bytes" in message
    assert "0" in message


def test_a_boolean_error_names_the_offending_value(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"log_mouse_movement": "yes"}))
    with pytest.raises(ConfigError) as excinfo:
        Config.load(path)
    assert "log_mouse_movement" in str(excinfo.value)
    assert "yes" in str(excinfo.value)
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `python -m pytest windows_keylogger/tests/test_config.py -v`
Expected: FAIL — `max_bytes must be an integer` names neither the value nor, for the minimum check, the offending number in the "must be an integer" branch.

- [ ] **Step 3: Rewrite the validation messages**

In `windows_keylogger/config.py`, change the four validators so that each message names the setting and the rejected value:

- `_validate_int`: `f"{name} must be an integer, got {value!r}"` and `f"{name} must be >= {minimum}, got {value!r}"`.
- `_validate_number`: `f"{name} must be a number, got {value!r}"` and `f"{name} must be >= {minimum}, got {value!r}"`.
- `_validate_bool`: `f"{name} must be true or false, got {value!r}"`.
- `_validate_str`: `f"{name} must be a string, got {value!r}"`.

Keep the existing `log_format` and `log_file` messages as they are — they already name the value.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `python -m pytest windows_keylogger/tests/test_config.py -v` — Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add windows_keylogger/config.py windows_keylogger/tests/test_config.py
git commit -m "feat: name the offending value in configuration errors"
```

---

### Task 6: A shutdown-safe `LogWriter.__del__`

**Files:**
- Modify: `windows_keylogger/writer.py` — `LogWriter`
- Test: `windows_keylogger/tests/test_writer.py`

**Interfaces:**
- Consumes: `LogWriter.close()` and `LogWriter._close_handle()` (unchanged).
- Produces: a `LogWriter` that closes its file handle when garbage-collected without a `close()` call, and never raises during interpreter shutdown.

- [ ] **Step 1: Write the failing tests**

Add to `windows_keylogger/tests/test_writer.py`:

```python
def test_a_dropped_writer_closes_its_handle(tmp_path):
    path = tmp_path / "keylog.log"
    writer = LogWriter(path)
    writer.write(event("KEY", {"key": "h"}))
    handle = writer._handle
    assert handle is not None

    writer.__del__()

    assert handle.closed
    assert writer._handle is None


def test_deleting_a_writer_never_raises(tmp_path):
    """Interpreter shutdown tears down module globals; __del__ must cope."""
    writer = LogWriter(tmp_path / "keylog.log")
    writer.__dict__["_handle"] = None
    writer.__del__()  # must not raise
```

Use the existing `event(...)` helper if `test_writer.py` already has one; otherwise build an `Event` with `Event(timestamp=datetime.now(timezone.utc), kind="KEY", details={"key": "h"})`.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `python -m pytest windows_keylogger/tests/test_writer.py -v`
Expected: FAIL — `LogWriter` has no `__del__`, so `AttributeError`.

- [ ] **Step 3: Implement `__del__`**

In `windows_keylogger/writer.py`, add to `LogWriter`:

```python
    def __del__(self) -> None:
        """Close the handle if the writer was dropped without close().

        During interpreter shutdown module globals may already be gone, so
        every failure here is swallowed: a destructor must never raise.
        """
        try:
            self.close()
        except Exception:
            pass
```

`close()` already takes `self._lock` and calls `_close_handle()`; both are safe to call twice.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `python -m pytest windows_keylogger/tests/test_writer.py -v` — Expected: PASS.

- [ ] **Step 5: Run the whole suite, then commit**

Run: `python -m pytest -v` — Expected: PASS.

```bash
git add windows_keylogger/writer.py windows_keylogger/tests/test_writer.py
git commit -m "fix: close the log handle when the writer is dropped"
```

---

### Task 7: Repository hygiene — CI, release workflow, templates, configs

**Files:**
- Create: `.github/workflows/ci.yml`
- Create: `.github/workflows/release.yml`
- Create: `.github/ISSUE_TEMPLATE/bug_report.yml`
- Create: `.github/ISSUE_TEMPLATE/feature_request.yml`
- Create: `.github/ISSUE_TEMPLATE/config.yml`
- Create: `.github/PULL_REQUEST_TEMPLATE.md`
- Create: `.github/dependabot.yml`
- Create: `.editorconfig`
- Create: `.gitattributes`
- Create: `CHANGELOG.md`
- Modify: `.gitignore` — add `.serena/`, `.superpowers/`, `.remember/`
- Modify: `requirements.txt` — drop `pytest`
- Modify: `CONTRIBUTING.md` — install line and the stale `keylogger/tests` paths
- Modify: `pyproject.toml` — add `[tool.ruff]`

**Interfaces:**
- Consumes: the renamed package and the console script `windows-keylogger` (Tasks 1–2).
- Produces: a CI workflow that runs the suite on Windows for Python 3.11 and 3.13, a lint job, a build job that asserts the wheel contains `windows_keylogger/`, and a tag-triggered release workflow.

- [ ] **Step 1: Write the ruff configuration**

Append to `pyproject.toml`:

```toml
[tool.ruff]
line-length = 88
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B"]

[tool.ruff.lint.per-file-ignores]
"windows_keylogger/tests/*" = ["E501"]
```

- [ ] **Step 2: Write `.github/workflows/ci.yml`**

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

permissions:
  contents: read

jobs:
  test:
    runs-on: windows-latest
    strategy:
      fail-fast: false
      matrix:
        python-version: ["3.11", "3.13"]
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python-version }}
      - name: Install
        run: python -m pip install -e ".[dev,lint]"
      - name: Test
        run: python -m pytest windows_keylogger/tests -v

  lint:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.13"
      - name: Install
        run: python -m pip install -e ".[dev,lint]"
      - name: Lint
        run: ruff check .
      - name: Format check
        run: ruff format --check .

  build:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.13"
      - name: Install
        run: python -m pip install ".[build]"
      - name: Build
        run: python -m build
      - name: Check the distributions
        run: twine check dist/*
      - name: The wheel must contain the renamed package
        shell: pwsh
        run: |
          python -c "import zipfile,glob,sys; names=[n for n in zipfile.ZipFile(glob.glob('dist/*.whl')[0]).namelist()]; assert any(n.startswith('windows_keylogger/') for n in names), names; assert not any(n.startswith('keylogger/') for n in names), names; print('wheel contains windows_keylogger/')"
      - uses: actions/upload-artifact@v4
        with:
          name: dist
          path: dist/
```

- [ ] **Step 3: Write `.github/workflows/release.yml`**

```yaml
name: Release

on:
  push:
    tags: ["v*"]

permissions:
  contents: write

jobs:
  release:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.13"
      - name: Install
        run: python -m pip install ".[build]"
      - name: Build
        run: python -m build
      - name: Publish the release
        env:
          GH_TOKEN: ${{ github.token }}
        run: |
          gh release create "${{ github.ref_name }}" dist/* --title "Windows Keylogger ${{ github.ref_name }}" --generate-notes
```

- [ ] **Step 4: Write the issue and pull-request templates**

`.github/ISSUE_TEMPLATE/bug_report.yml` — a form with `title`, `what-happened` (textarea), `expected` (textarea), `log excerpt` (textarea, optional), `windows version` (input), `python version` (input), and a note that **security problems must not be filed here** but reported through the private advisory form at `https://github.com/Ahmed-M-Ezzat/windows-keylogger/security/advisories/new`.

`.github/ISSUE_TEMPLATE/feature_request.yml` — a form with `title`, `what it would improve` (textarea), `alternatives considered` (textarea), and the same security-reporting note.

`.github/ISSUE_TEMPLATE/config.yml`:

```yaml
blank_issues_enabled: false
contact_links:
  - name: Report a security problem privately
    url: https://github.com/Ahmed-M-Ezzat/windows-keylogger/security/advisories/new
    about: Please report security issues privately through GitHub's advisory form, not as a public issue.
```

`.github/PULL_REQUEST_TEMPLATE.md` — a short checklist: tests added or updated and passing; `windows_keylogger/tests/test_no_network.py` still passes; no new runtime dependency; no concealment features (process hiding, name spoofing, autorun, AV/EDR evasion) and no tray suppression; the README updated if user-visible behaviour changed.

- [ ] **Step 5: Write `.github/dependabot.yml`, `.editorconfig`, `.gitattributes` and `CHANGELOG.md`**

`.github/dependabot.yml`:

```yaml
version: 2
updates:
  - package-ecosystem: pip
    directory: "/"
    schedule:
      interval: weekly
  - package-ecosystem: github-actions
    directory: "/"
    schedule:
      interval: weekly
```

`.editorconfig`:

```ini
root = true

[*]
charset = utf-8
end_of_line = lf
insert_final_newline = true
trim_trailing_whitespace = true
indent_style = space
indent_size = 4

[*.{yml,yaml,json}]
indent_size = 2

[*.md]
trim_trailing_whitespace = false
```

`.gitattributes`:

```gitattributes
* text=auto eol=lf
*.py text eol=lf
*.pyw text eol=lf
*.md text eol=lf
*.toml text eol=lf
*.txt text eol=lf
*.bat text eol=crlf
*.png binary
```

`CHANGELOG.md`:

```markdown
# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-11-29

### Added

- Consent-based keyboard and mouse recorder for Windows 10 and 11.
- Global capture with modifier-aware key naming (`<CTRL>+c`).
- Layout-aware character recovery, so punctuation under a modifier resolves
  to the character the layout produces.
- System-tray indicator that is always visible, with pause/resume, open-log
  and quit actions.
- Global hotkey to pause and resume capture.
- Text and JSON Lines log formats, with size-based rotation.
- `--dry-run` mode that prints events and writes nothing.
- Windows-only CI running the test suite, the linter and a packaging check.
```

- [ ] **Step 6: Update `.gitignore`, `requirements.txt` and `CONTRIBUTING.md`**

`.gitignore` — append:

```
.serena/
.superpowers/
.remember/
```

`requirements.txt` — leave only the three runtime dependencies (`pynput>=1.7,<2.0`, `pystray>=0.19,<1.0`, `Pillow>=10.0`); remove the `pytest` line.

`CONTRIBUTING.md` — replace the install step with `python -m pip install -e ".[dev,lint]"` and change every `keylogger/tests` path to `windows_keylogger/tests` (lines 15 and 28), and every `python -m pytest keylogger/tests -v` to `python -m pytest windows_keylogger/tests -v`.

- [ ] **Step 7: Verify the suite still passes and the tree is clean**

Run: `python -m pytest -v` — Expected: PASS.
Run: `git status --porcelain` — Expected: no output other than the files this task added.

- [ ] **Step 8: Commit**

```bash
git add .github .editorconfig .gitattributes CHANGELOG.md .gitignore requirements.txt CONTRIBUTING.md pyproject.toml
git commit -m "ci: add continuous integration, a release workflow and repository hygiene files"
```

---

### Task 8: Rewrite the README for an educational audience

**Files:**
- Modify: `README.md` (full rewrite)
- Test: `windows_keylogger/tests/test_docs.py` (extend), `windows_keylogger/tests/test_cli.py` (extend)

**Interfaces:**
- Consumes: every flag the CLI accepts, including `--version` (Task 3); the default log directory (Task 4); the log format and configuration keys (unchanged).
- Produces: a README that a peer can follow from a cold clone to a running recorder, and a "How the code works" module map.

- [ ] **Step 1: Write the failing test for the documented quickstart**

Add to `windows_keylogger/tests/test_cli.py`:

```python
def test_the_documented_quickstart_exits_zero(fakes, capsys):
    """The README's first command must work for a peer copying it."""
    tray_factory, controller_factory, _, _ = fakes
    status = main(
        ["--dry-run", "--duration", "1"],
        tray_factory=tray_factory,
        controller_factory=controller_factory,
    )
    assert status == 0
    assert "KEY" in capsys.readouterr().out
```

Extend `windows_keylogger/tests/test_docs.py` with:

```python
def test_readme_documents_the_new_names():
    assert "windows-keylogger" in README
    assert "windows_keylogger" in README
    assert "Windows Keylogger" in README


def test_readme_explains_how_the_code_works():
    assert "How the code works" in README
    for module in (
        "capture.py",
        "events.py",
        "win32_layout.py",
        "writer.py",
        "tray.py",
        "config.py",
        "cli.py",
    ):
        assert module in README


def test_readme_documents_the_version_flag():
    assert "--version" in README
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `python -m pytest windows_keylogger/tests/test_docs.py windows_keylogger/tests/test_cli.py -v`
Expected: FAIL — the README still says `keylogger`, `python -m keylogger` and `keylogger-monitor`.

- [ ] **Step 3: Rewrite `README.md`**

The README must contain, in this order, with these section headings:

1. `# Windows Keylogger` — one paragraph: a consent-based keyboard and mouse recorder for Windows, written to be *read*, not hidden; no network code; educational.
2. `## ⚠️ Consent and legal notice — read this first` — **keep the existing wording**. It must still contain the heading text `Consent and legal notice`, the words `password` and `authorized`, and the paragraph beginning "This project contains no concealment features, by design." including the sentence "It does not hide from Task Manager or Process Explorer".
3. `## What it does not do` — **keep the existing bullets**. The phrase `no network access` must survive.
4. `## Requirements` — Windows 10 or 11; Python 3.11 or newer; ~40 MB of free disk for the dependencies.
5. `## Install` — `git clone https://github.com/Ahmed-M-Ezzat/windows-keylogger.git`, `cd windows-keylogger`, `python -m pip install -e .`; then a note that the project is **not** published on PyPI and why: the name is deliberately left unclaimed so it stays available.
6. `## Quick start` — three ordered steps a peer can copy verbatim:
   - `windows-keylogger --dry-run --duration 10` (safe: writes nothing),
   - `windows-keylogger` (records to the default log file),
   - `windows-keylogger --log-file ./session.log --format jsonl --duration 60`.
   Explain that the tray icon appears and is the indicator of running state.
7. `## Usage` — the flag table, including `--version`; keep the sentence "**There is no `--no-tray` and no `--no-console`.**" and the exit codes `0`, `1`, `2`, `130`.
8. `## Running in the background` — `pythonw -m windows_keylogger` and double-clicking `run_background.pyw`; the blue/grey tray states; the tray menu; the `Ctrl+Alt+K` hotkey.
9. `## Log format` — keep the existing text/JSONL examples, updating the file path examples if they mention the old folder.
10. `## Configuration` — keep the existing key table; update the "Where the log goes" bullet to `%LOCALAPPDATA%\WindowsKeylogger\keylog.log` and `~/.local/share/windows-keylogger/keylog.log`.
11. `## How the code works` — **new, and the main educational payload.** One short paragraph per module, each ending with a "try this" experiment:
    - `capture.py` — turns pynput events into log events; the adapters are duck-typed, so the tests fake pynput instead of installing it. *Try this:* open `windows_keylogger/tests/test_capture.py` and add a fake key.
    - `events.py` — holds the modifier state and renders the token; the canonical modifier order is CTRL, SHIFT, ALT, CMD. *Try this:* press Ctrl+Alt+Shift+K and predict the token before running it.
    - `win32_layout.py` — Windows reports ctrl+letter as the C0 control code, and ctrl+punctuation with no character at all; the layout is asked through `MapVirtualKeyExW` and `ToUnicodeEx` what the key really produces. *Try this:* run the tool on a non-US layout and press the key that types `;` — the log shows the character your layout produces.
    - `writer.py` — thread-safe appends with size-triggered rotation; the log is opened owner-only on POSIX. *Try this:* set `max_bytes` to `1024` and watch the `.1` file appear.
    - `tray.py` — the mandatory indicator; the icon is never suppressed. *Try this:* read `set_tray_state` and predict the tooltip after a pause.
    - `config.py` — every value is validated; an invalid value is an error, never a silent fallback. *Try this:* write `{"max_bytes": 0}` into a config file and read the error.
    - `cli.py` — wires the modules together; the tray and the capture controller are injected so the whole wiring is testable headless. *Try this:* run `windows-keylogger --dry-run --duration 1` and read the `START` and `STOP` lines.
12. `## How to detect this tool` — **keep the heading and the meaning**, updating the artifacts to the renamed ones: the tray titles `Windows Keylogger - capturing` (blue) and `Windows Keylogger - paused` (grey); the process `python.exe -m windows_keylogger` or `pythonw.exe`; the log file at `%LOCALAPPDATA%\WindowsKeylogger\keylog.log`; the `Ctrl+Alt+K` hotkey; the `run_background.pyw` launcher.
13. `## Troubleshooting` — a short table: *the tray icon does not appear* (the run exited with code 2; the console prints the reason), *the log file is empty* (the tool is paused; the tray is grey), *`ModuleNotFoundError: pynput`* (install the dependencies with `pip install -e .`), *the hotkey does not work* (another application already owns `Ctrl+Alt+K`; the tool warns and carries on), *the log file is locked* (the tool reports the write failure on stderr and keeps running).
14. `## Legal and safety` — consent, jurisdiction, and the fact that the log is a secret of the highest sensitivity.
15. `## Contributing` — `pip install -e ".[dev,lint]"`, `python -m pytest windows_keylogger/tests -v`, `ruff check .`, tests first, no concealment features, and a pointer to `CONTRIBUTING.md` and `SECURITY.md`.
16. `## License` — MIT, linking `LICENSE`.

Every `--flag` the parser accepts must appear in the README (the existing `test_readme_documents_every_command_line_flag` enforces this, now including `--version`).

- [ ] **Step 4: Run the documentation tests**

Run: `python -m pytest windows_keylogger/tests/test_docs.py windows_keylogger/tests/test_cli.py -v`
Expected: PASS.

- [ ] **Step 5: Run the whole suite, then commit**

Run: `python -m pytest -v` — Expected: PASS.

```bash
git add README.md windows_keylogger/tests/
git commit -m "docs: rewrite the README for an educational audience"
```

---

### Task 9: Security reporting channel and the public docs layout

**Files:**
- Modify: `SECURITY.md`
- Move: the design documents to `docs/design/` (`git mv`)
- Modify: `CONTRIBUTING.md` — the docs path, if it references the old location

**Interfaces:**
- Consumes: the repository URL `https://github.com/Ahmed-M-Ezzat/windows-keylogger` (Task 2).
- Produces: `SECURITY.md` naming a real private reporting channel, and the design documents published under a path that reads well to a public reader.

- [ ] **Step 1: Move the docs tree**

Run: `git mv` the old internal docs directory to `docs/design/` (it was
published under a working-tool path; it is renamed so it reads well to the
public).

After this move the spec is at `docs/design/specs/2026-11-29-shipping-windows-keylogger-design.md` and this plan at `docs/design/plans/2026-11-29-shipping-windows-keylogger.md`.

- [ ] **Step 2: Update `SECURITY.md`**

Replace the "report this privately" sentence with the real channel:

```markdown
## Reporting a vulnerability

Please report security issues **privately**, through GitHub's private advisory
form:

https://github.com/Ahmed-M-Ezzat/windows-keylogger/security/advisories/new

That opens a private thread visible only to you and the maintainer, so a
report is not public until it is fixed and released. Please do not file a
security problem as a public issue.

We aim to acknowledge a report within seven days.
```

Keep the rest of `SECURITY.md` — in particular the out-of-scope list, which
closes requests for concealment features.

- [ ] **Step 3: Check for stale references to the old docs path**

Run: `git grep -n` for the old docs path — Expected: no output (the tree
has been renamed, and no document still points at the old path).

- [ ] **Step 4: Commit**

```bash
git add -A
git commit -m "docs: publish the design documents under docs/design and name a private reporting channel"
```

---

### Task 10: Sweep test for stale names

**Files:**
- Create: `windows_keylogger/tests/test_no_stale_names.py`
- Test: `windows_keylogger/tests/test_no_stale_names.py`

**Interfaces:**
- Consumes: the renamed tree (Tasks 1–9).
- Produces: a test that fails if any tracked file still refers to the old `keylogger` names, and a check that the `.pyw` launcher imports the new package.

- [ ] **Step 1: Write the test**

Create `windows_keylogger/tests/test_no_stale_names.py`:

```python
"""No file in the repository may still refer to the old names.

A stale reference is invisible to the test suite and fatal to a peer: a
README that tells them to run `python -m keylogger`, or a launcher that
imports a package that no longer exists, fails only after they have
installed it and trusted it.
"""

import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

#: Files that legitimately contain the word: generated output, the ignore
#: rules, and this test.
ALLOWED = {
    ".gitignore",
    "windows_keylogger/tests/test_no_stale_names.py",
}

#: The old name, not preceded by the new one.
STALE = re.compile(r"(?<!windows-)(?<!windows_)(?<!Windows)\bkeylogger\b", re.IGNORECASE)


def _text_files():
    for path in PROJECT_ROOT.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(PROJECT_ROOT).as_posix()
        if relative.startswith((".git/", ".pytest_cache/", "build/", "dist/")):
            continue
        if relative in ALLOWED or relative.endswith((".pyc", ".log")):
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
            if STALE.search(line):
                offenders.append(f"{relative}:{number}: {line.strip()}")
    assert not offenders, "stale references to the old name:\n" + "\n".join(offenders)


def test_the_background_launcher_imports_the_renamed_package():
    launcher = (PROJECT_ROOT / "windows_keylogger" / "run_background.pyw").read_text(
        encoding="utf-8"
    )
    assert "from windows_keylogger.cli import main" in launcher
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `python -m pytest windows_keylogger/tests/test_no_stale_names.py -v`
Expected: FAIL, listing the files that still use the old name.

- [ ] **Step 3: Fix every offender the test reports**

Replace each stale reference with the new name. Where the reference is prose that is *supposed* to name the old tool — for example a sentence in the README explaining the rename — rewrite the sentence so it does not contain the bare old name (for instance: "the package was renamed from `keylogger` to `windows_keylogger`" is fine only if the word appears as `windows_keylogger`; otherwise say "the project was renamed before its first public release").

- [ ] **Step 4: Run the test to verify it passes**

Run: `python -m pytest windows_keylogger/tests/test_no_stale_names.py -v` — Expected: PASS.

- [ ] **Step 5: Run the whole suite, then commit**

Run: `python -m pytest -v` — Expected: PASS.

```bash
git add -A
git commit -m "test: forbid stale references to the old package name"
```

---

### Task 11: Publish the public repository

**Files:**
- No source files change. This task creates the GitHub repository, pushes `main`, tags `v1.0.0` and publishes the release.

**Interfaces:**
- Consumes: the renamed tree on `main` (Tasks 1–10), the GitHub owner `Ahmed-M-Ezzat`, and a `gh` CLI authenticated against that account.
- Produces: a public repository at `https://github.com/Ahmed-M-Ezzat/windows-keylogger` with its description, topics, issues and discussions enabled, and a published `v1.0.0` release.

- [ ] **Step 1: Verify the tree is clean and the suite is green**

Run: `git status --porcelain` — Expected: no output.
Run: `python -m pytest -v` — Expected: PASS.

- [ ] **Step 2: Make `main` the completed branch**

```bash
git switch main
git merge --ff-only feature/keylogger-v1
git branch -d feature/keylogger-v1
```

If `main` is already an ancestor of the completed work, the merge is a no-op fast-forward; if it reports "not possible to fast-forward", stop and report it rather than forcing a reset.

- [ ] **Step 3: Create the public repository and push**

```bash
gh repo create windows-keylogger --public --source . --remote origin --description "Consent-based keyboard and mouse activity recorder for Windows, for education."
git push -u origin main
```

- [ ] **Step 4: Set the repository information**

```bash
gh repo edit windows-keylogger \
  --description "Consent-based keyboard and mouse activity recorder for Windows, for education. Local logs only, no network code, no concealment — written to be read and studied." \
  --homepage "https://github.com/Ahmed-M-Ezzat/windows-keylogger" \
  --enable-issues=true \
  --enable-wiki=false \
  --enable-discussions=true \
  --add-topic windows \
  --add-topic keylogger \
  --add-topic keyboard \
  --add-topic mouse \
  --add-topic input-monitoring \
  --add-topic security-education \
  --add-topic education \
  --add-topic pynput \
  --add-topic python \
  --add-topic privacy
```

If `--enable-discussions` fails because the repository has no discussion category, create one with `gh api -X POST repos/Ahmed-M-Ezzat/windows-keylogger/discussions/categories -f name=General -f description='General questions about the project'` and repeat the edit. If that also fails, continue without discussions and note it.

- [ ] **Step 5: Tag and publish the release**

```bash
git tag -a v1.0.0 -m "Windows Keylogger 1.0.0"
git push origin v1.0.0
```

The tag push runs `.github/workflows/release.yml`, which builds the sdist and wheel and creates the release. Watch it with `gh run watch` (list with `gh run list --limit 5`), and check that the release exists with `gh release view v1.0.0`.

If the release workflow fails, fix the workflow, push the fix to `main`, and re-tag as `v1.0.1` — do not move the published `v1.0.0` tag.

- [ ] **Step 6: Verify the public repository**

```bash
gh repo view windows-keylogger --json name,visibility,description,url,homepageUrl,topics,defaultBranchRef
```

Expected: `visibility` is `PUBLIC`, `defaultBranchRef` is `main`, the description and homepage are set, and the topics list is present.

- [ ] **Step 7: Record the outcome in the SDD ledger**

Append a "Public release" section to `.superpowers/sdd/2026-11-28-keylogger/progress.md` recording: the repository URL, the release tag, the CI run URL, the final test count, and the two deferred minors now closed. The ledger is gitignored, so this commit is optional — make it if the file is tracked, otherwise skip.

---

## Self-review

- **Spec coverage:** §5.1 identity → Tasks 1, 2, 3, 4. §5.2 single version source → Task 2. §5.3 packaging metadata → Task 2. §5.4 `--version` and banner → Task 3. §5.5.1 `--version` → Task 3; §5.5.2 `__del__` → Task 6; §5.5.3 config errors → Task 5. §5.6 hygiene files → Task 7; §5.7 README → Task 8. §5.8 testing → Tasks 2, 3, 8, 10. §5.9 CI green build → Task 7. §6 risks → Task 7 (R1), Task 8 (R2), Task 1 + Task 10 (R3), Task 4 (R4), Task 2 (R5). §7 hand-off and the security channel → Tasks 9 and 11.
- **Step scan:** every step names one action with a checkable result; the bodies given are the ones the spec pins (exact strings, exact metadata, exact assertions).
- **Type consistency:** `windows_keylogger.__version__` (Tasks 2, 3); `ConfigError` messages (Task 5); `LogWriter.close`/`_handle` (Task 6); console script `windows-keylogger` (Tasks 2, 3, 8, 11); repository URL (Tasks 2, 9, 11) — consistent throughout.
- **Review focus:** all five lines are pinned by a test — 1 and 5 in Task 10, 2 in Tasks 2 and 7, 3 in Task 3, 4 in Task 8.
- **Proportion:** the plan states decisions and test assertions; the code bodies it fixes are the strings the spec pins. It is roughly the length of the spec, not a transcript of the program.
