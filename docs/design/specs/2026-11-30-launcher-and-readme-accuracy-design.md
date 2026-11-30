# Launcher placement and README accuracy — design

**Date:** 2026-11-30
**Status:** approved for planning
**Scope:** fix the README's inaccurate install/usage claims, and move the
background launcher to the repository root (Option A).

---

## Intent and the why

The README is the only documentation a user has before they install this
tool. A user who follows it literally should end up with a working
installation and a working background launcher.

An audit of the README against the actual package found that several of its
claims are wrong. Two of them actively mislead a reader:

1. The README says to double-click `run_background.pyw` in Explorer, as if
   the file sits in the repository root. It does not — it sits in
   `windows_keylogger/`. Worse, the launcher **cannot work from there**:
   Python puts the *script's own directory* on `sys.path[0]`, so a launcher
   inside the package tries to import `windows_keylogger` from a directory
   that contains no `windows_keylogger` package. Verified directly:

   ```
   $ python windows_keylogger/run_background.pyw --version
   ModuleNotFoundError: No module named 'windows_keylogger'
   ```

   The file only works today because the package is pip-installed, which
   makes the import resolve from site-packages rather than from the
   script's directory. That is an accident, not a design.

2. The README says the project is "seven small modules". The package has
   **eleven** `.py` files. The seven documented are a subset; `hotkey.py`
   and `icon.py` are live runtime modules that the README never mentions,
   so a reader following the "read them in this order and you will
   understand the whole recorder" claim would miss them.

The rest are imprecise rather than wrong, but they are the kind of detail
that erodes trust in a security-education project whose whole point is
that it tells you the truth about what it does.

---

## Goals

- A user who clones the repository, installs the runtime dependencies, and
  double-clicks `run_background.pyw` gets a working, console-less run.
- The launcher ships inside the wheel, so an installed copy is not missing
  the file the README points at.
- Every factual claim in the README about this project is true.
- The test suite pins the claims that can drift, so they stay true.

## Non-goals

- No behaviour change to capture, logging, the tray, or the hotkey.
- No new runtime dependency.
- No change to the public API or the console-script name.
- No reformatting of unrelated README prose.

## Constraints

- The package deliberately has **no network code**, and a test enforces
  that on every build. The launcher must not weaken that.
- The suite must stay headless — no display, no input device, no tray.
- Ruff does not lint `.pyw` files, so a root-level launcher is outside the
  lint target. It must therefore be checked by tests instead.
- `setuptools` `package-data` can only include files **inside** a package
  directory. A root-level file cannot be shipped that way.
- The repository has a `test_no_stale_names.py` guard that scans every
  tracked file for references to the pre-rename package name, and it
  currently pins the launcher's old path explicitly.

---

## Approaches considered

### Shipping the root-level launcher

**A1 — `script-files` (chosen).** setuptools has a `script-files` key that
ships arbitrary root-level files. The wheel then carries it as
`<dist>.data/scripts/run_background.pyw`, and pip installs it into the
environment's `Scripts/` directory.

Verified end to end: the file appears in the built wheel, lands in
`Scripts/` on install, and runs correctly — both for a wheel install and
for an editable install. It also keeps the repository root as the single
copy of the file, so there is no second version to keep in sync.

**A2 — `package-data` plus a copy inside the package.** Ship a copy of the
launcher as package data and keep the root file as the user-facing one.
Rejected: it means two copies of the same launcher in the tree, and the
package copy would reintroduce exactly the broken import path that Option A
exists to fix.

**A3 — root file only, not shipped in the wheel.** Simplest, and it fixes
the Explorer case. Rejected because the README's install section tells
users to install from a clone, and a user who installs the wheel would
find the launcher missing.

**A4 — a `run_background.py` console script plus a `.pyw` wrapper.** Adds a
second entry point for the same job. Rejected as redundant: the existing
`windows-keylogger` console script already covers the console case, and
`pythonw -m windows_keylogger` already covers the background case.

### The import problem the move fixes

A root-level launcher works from a bare clone because `sys.path[0]` is the
repository root, which *does* contain the `windows_keylogger` package
directory. Verified with dependencies installed but the package not
installed:

```
$ python run_background.pyw --version
windows-keylogger 1.0.2
```

The same launcher installed into `Scripts/` works because the package is
in site-packages by then.

### Which README inaccuracies to fix

Each was verified against the code rather than estimated.

| Claim | Reality | Action |
| --- | --- | --- |
| "seven small modules" | 11 `.py` files; `hotkey.py` and `icon.py` undocumented | Correct the count; document the two missing modules |
| "About 40 MB of free disk for the dependencies" | 16.4 MB measured (Pillow 15.6, pynput 0.6, pystray 0.2) | Correct to ~20 MB |
| `pip install -r requirements.txt` "to run the tool without the console script" | Installs no package; `python -m windows_keylogger` then only resolves from the repository root | State the cwd constraint explicitly |
| "Python 3.11 or newer" | Correct, but `classifiers` omits 3.14, which the project is tested against locally | Add the 3.14 classifier |

The Python-version **requirement** itself is accurate and stays as is.

---

## The design

### 1. Move the launcher to the repository root

`windows_keylogger/run_background.pyw` becomes `run_background.pyw`. Its
content is unchanged apart from its docstring, which should explain that
it lives at the root so that a double-click works from a bare clone.

```python
"""Console-less launcher.

Double-click this file in Explorer to start the recorder with no console
window.  The system-tray icon remains as the visible indicator of capture.
"""

from windows_keylogger.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
```

### 2. Ship it with `script-files`

In `pyproject.toml`:

```toml
[tool.setuptools]
packages = ["windows_keylogger", "windows_keylogger.tests"]
script-files = ["run_background.pyw"]
```

This is the only mechanism setuptools offers for shipping a root-level
file, and it is verified to work for both wheel and editable installs.

### 3. Update the guard that pins the launcher

`test_no_stale_names.py` currently reads the launcher from
`windows_keylogger/run_background.pyw`. That path moves to the repository
root. The test keeps its purpose — pinning that the launcher imports the
renamed package — at the new path.

`test_no_network.py` enumerates first-party modules with
`PACKAGE_ROOT.rglob("*.pyw")`. Once the launcher leaves the package, that
glob no longer finds it, so the launcher would silently drop out of the
no-network scan. The scan must be extended to include the repository root
launcher, or the anti-goal loses coverage on the very file we are moving.

### 4. Correct the README

- **"seven small modules" → eleven.** The "How the code works" section
  gains two new subsections, `hotkey.py` and `icon.py`, written in the same
  voice as the existing seven, each ending with a "Try this:" prompt.
- **"About 40 MB" → "About 20 MB"**, matching the 16.4 MB measured.
- **The requirements-only path** gains a sentence stating that it does not
  install the package, so `python -m windows_keylogger` works only from the
  repository root. This is the honest description of what that path buys.
- **`run_background.pyw`** is described as being in the repository root,
  which is now true.
- The "How to detect this tool" section keeps mentioning the `.pyw`
  launcher; the path it names becomes accurate.

### 5. Pin the claims with tests

The README is already treated as a deliverable — `test_docs.py` exists
precisely to keep it in step with the code. This change extends that
approach to the claims that just drifted:

- A test asserting the README's module list covers every runtime module
  in the package, so a new module cannot be added without being
  documented. This is what would have caught the `hotkey.py` / `icon.py`
  omission.
- A test asserting the launcher exists at the repository root and that
  `pyproject.toml` ships it via `script-files`, so the file cannot be
  moved or unshipped without a test failing.

### 6. Classifiers

Add `Programming Language :: Python :: 3.14` to `pyproject.toml`.

---

## What is left to the builder

- Move the file with `git mv` so history follows it.
- Update `pyproject.toml` (`script-files` + the 3.14 classifier).
- Update `test_no_stale_names.py` (new launcher path) and
  `test_no_network.py` (keep the launcher in the no-network scan).
- Add the two new README subsections and correct the three inaccurate
  claims.
- Add the two new tests to `test_docs.py` / `test_package.py`.
- Update `CHANGELOG.md`.
- Run the full suite, `ruff check`, `ruff format --check`, and a wheel
  build; confirm the wheel contains the launcher.
- Note: the user's own environment currently has a stale editable install
  pointing at a temp directory (`Temp\lastverify`), so `pip install -e .`
  must be re-run in the repository for the console script to reflect local
  changes.
