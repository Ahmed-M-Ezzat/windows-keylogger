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
