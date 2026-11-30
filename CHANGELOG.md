# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed

- Moved `run_background.pyw` to the repository root. Inside the package
  directory the launcher could not import the package — Python puts the
  script's own directory on `sys.path[0]` — so a double-click worked only
  because the package happened to be pip-installed.
- Corrected the README's module count (seven → eleven) and documented the
  two runtime modules it never mentioned, `hotkey.py` and `icon.py`.
- Corrected the README's dependency-size claim (40 MB → 20 MB, measured at
  16.4 MB) and stated that the requirements-only install path does not
  install the package, so `python -m windows_keylogger` works only from the
  repository root.

### Added

- The launcher is now shipped in the wheel through setuptools
  `script-files`, so an installed copy is no longer missing the file the
  README points at.
- The `Programming Language :: Python :: 3.14` classifier.

## [1.0.2] - 2026-11-30

### Fixed

- Kept the design documents out of the ruff target. Ruff 0.17 started
  formatting the Python blocks embedded in Markdown, so a routine lint
  upgrade reformatted the quoted code in `docs/design/` and failed
  `ruff format --check` in CI.
- Bumped the development and CI dependencies: `ruff` 0.14.4 → 0.17.6,
  `pytest` to `<10.0`, and the GitHub Actions to `checkout@v7`,
  `setup-python@v7` and `upload-artifact@v7`.

## [1.0.1] - 2026-11-29

### Fixed

- Removed the `License :: OSI Approved :: MIT License` classifier, which
  setuptools rejects alongside the PEP 639 `license = "MIT"` expression. The
  package now builds.
- Allowed a `twine` release that can read the Metadata-Version 2.4 the build
  produces, so `twine check` no longer rejects a valid distribution.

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
