# Launcher placement and README accuracy — implementation plan

**Date:** 2026-11-30
**Spec:** `docs/design/specs/2026-11-30-launcher-and-readme-accuracy-design.md`
**Branch:** `feature/launcher-and-readme-accuracy`

## Context

The README is the only documentation a user has before installing this tool.
Two of its claims are actively misleading:

1. It tells the reader to double-click `run_background.pyw` as if the file
   sat in the repository root. It sits in `windows_keylogger/`, where it
   cannot work from a bare clone: Python puts the *script's own directory*
   on `sys.path[0]`, so the launcher there tries to import
   `windows_keylogger` from a directory containing no such package.
2. It calls the project "seven small modules". The package has eleven `.py`
   files, and `hotkey.py` and `icon.py` — live runtime modules — are
   undocumented.

The fix: move the launcher to the repository root, ship it in the wheel
with setuptools `script-files`, correct the inaccurate README claims, and
pin the claims that can drift with tests.

## Global Constraints

- No behaviour change to capture, logging, the tray, or the hotkey.
- No new runtime dependency.
- No change to the public API or the console-script name.
- No reformatting of unrelated README prose.
- The package deliberately has **no network code**, and a test enforces that
  on every build. The launcher must not weaken that.
- The suite must stay headless — no display, no input device, no tray.
- Ruff does not lint `.pyw` files, so a root-level launcher is outside the
  lint target. It must therefore be checked by tests instead.
- `setuptools` `package-data` can only include files **inside** a package
  directory; a root-level file must be shipped with `script-files`.
- `test_no_stale_names.py` pins the launcher's path explicitly, and
  `test_no_network.py` enumerates first-party modules with
  `PACKAGE_ROOT.rglob("*.pyw")`. Both must follow the move.

## Pre-flight

Shared interfaces between tasks:

| Producer | Consumer | Interface | Finding |
| --- | --- | --- | --- |
| Task 1 | Task 2 | `run_background.pyw` at the repository root | Task 2's README references the root path; Task 1 creates it. |
| Task 1 | Task 3 | `pyproject.toml` `[tool.setuptools] script-files` | Task 3's packaging test asserts on the key Task 1 adds. |
| Task 2 | Task 4 | README module list | Task 4's CHANGELOG entry describes the README change Task 2 makes. |

No conflict found; the spec is unambiguous on all three.

---

## Task 1: Move the launcher to the repository root

**Files:**

- Delete: `windows_keylogger/run_background.pyw`
- Create: `run_background.pyw` (via `git mv`, so history follows it)
- Modify: `windows_keylogger/tests/test_no_stale_names.py`
- Modify: `windows_keylogger/tests/test_no_network.py`

**Steps (RED-GREEN):**

1. Write the failing test in `test_no_stale_names.py`: the launcher lives at
   `PROJECT_ROOT / "run_background.pyw"`, and the old package path must not
   exist. Run it and watch it fail (the file is still in the package).
2. `git mv windows_keylogger/run_background.pyw run_background.pyw`.
   Update its docstring to explain that it lives at the root so that a
   double-click works from a bare clone. Content otherwise unchanged:

   ```python
   """Console-less launcher.

   Double-click this file in Explorer to start the recorder with no console
   window.  The system-tray icon remains as the visible indicator of capture.
   """

   from windows_keylogger.cli import main

   if __name__ == "__main__":
       raise SystemExit(main())
   ```

3. Write the failing test in `test_no_network.py`: the launcher at the
   repository root is included in the no-network scan. Watch it fail (the
   root file is not found by the package glob).
4. Extend `first_party_modules()` to include the root launcher, so the
   launcher keeps its no-network coverage. Run the whole suite.

**Expected:** the suite passes; `python run_background.pyw --version` prints
`windows-keylogger 1.0.2` from a bare clone (dependencies installed, package
not installed).

**Commit:** `git commit -m "move the background launcher to the repository root"`

---

## Task 2: Ship the launcher with `script-files`

**Files:**

- Modify: `pyproject.toml`
- Modify: `windows_keylogger/tests/test_package.py`

**Steps (RED-GREEN):**

1. Write the failing test in `test_package.py`: `pyproject.toml` declares
   `script-files = ["run_background.pyw"]` under `[tool.setuptools]`, and
   the file it names exists at the repository root. Watch it fail.
2. Add to `pyproject.toml`:

   ```toml
   [tool.setuptools]
   packages = ["windows_keylogger", "windows_keylogger.tests"]
   script-files = ["run_background.pyw"]
   ```

3. Build a wheel and confirm it contains the launcher at
   `windows_keylogger-1.0.2.data/scripts/run_background.pyw`.
4. Run the whole suite.

**Expected:** the suite passes and the wheel carries the launcher.

**Commit:** `git commit -m "ship the background launcher in the wheel"`

---

## Task 3: Correct the README

**Files:**

- Modify: `README.md`
- Modify: `windows_keylogger/tests/test_docs.py`

**Steps (RED-GREEN):**

1. Write the failing test in `test_docs.py`: the README's "How the code
   works" section names **every** runtime module in the package. Enumerate
   the package's `.py` files at test time and require each in the README.
   Watch it fail (the test must not read the package's runtime modules from
   the tests directory; exclude `tests/`).
2. Correct the claims:

   - "seven small modules" → **eleven**, and the "How the code works"
     section gains two new subsections, `hotkey.py` and `icon.py`, written in
     the same voice as the existing seven, each ending with a "Try this:"
     prompt.
   - "About **40 MB** of free disk for the dependencies" → "About **20 MB**",
     matching the 16.4 MB measured (Pillow 15.6, pynput 0.6, pystray 0.2).
   - The requirements-only install path gains a sentence stating that it
     does not install the package, so `python -m windows_keylogger` works
     only from the repository root.
   - `run_background.pyw` is described as being in the repository root, which
     is now true. The "How to detect this tool" section keeps mentioning the
     `.pyw` launcher; the path it names becomes accurate.
3. Run the whole suite.

**Expected:** the suite passes.

**Commit:** `git commit -m "correct the README's inaccurate claims"`

---

## Task 4: Pin the launcher placement with a test

**Files:**

- Modify: `windows_keylogger/tests/test_package.py`

**Steps (RED-GREEN):**

1. Write the failing test: the launcher exists at the repository root, and
   `pyproject.toml` ships it via `script-files` — so the file cannot be
   moved or unshipped without a test failing. (Task 2's test covers the
   `script-files` key; this task adds the file's existence at the root and
   its absence from the package directory as one placement contract.)
2. Make it pass.

**Expected:** the suite passes.

**Commit:** `git commit -m "pin the launcher's placement with a test"`

---

## Task 5: Classifiers, changelog, and final verification

**Files:**

- Modify: `pyproject.toml`
- Modify: `CHANGELOG.md`

**Steps:**

1. Write the failing test in `test_package.py`: the classifiers include
   `Programming Language :: Python :: 3.14`. Watch it fail.
2. Add the classifier to `pyproject.toml`.
3. Update `CHANGELOG.md`: add an `## [Unreleased]` section recording the
   launcher move, the `script-files` shipping, the README corrections and
   the new 3.14 classifier.
4. Final verification:
   - `python -m pytest windows_keylogger/tests -v` — the whole suite.
   - `ruff check .`
   - `ruff format --check .`
   - a wheel build, confirming the wheel contains the launcher.
   - `python run_background.pyw --version` from the repository root.
5. Commit.

**Expected:** all green.

**Commit:** `git commit -m "add the Python 3.14 classifier and update the changelog"`

---

## Note on the local environment

The developer's own environment has a stale editable install pointing at a
temp directory (`Temp\lastverify`), so `pip install -e .` must be re-run in
the repository for the console script to reflect local changes. This is a
local environment matter, not a change to the repository.
