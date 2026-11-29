# Pull request

Thanks for contributing. Please confirm the checklist below.

- [ ] Tests were added or updated, and they fail without this change.
- [ ] The whole suite passes: `python -m pytest windows_keylogger/tests -v`.
- [ ] `windows_keylogger/tests/test_no_network.py` still passes — the project
      contains no networking code.
- [ ] No new runtime dependency was added (or the change to
      `pyproject.toml` is justified in the description).
- [ ] No concealment features: no process hiding, no process-name spoofing,
      no autorun stealth, no antivirus/EDR evasion, and no way to suppress
      the system-tray icon.
- [ ] The README was updated if user-visible behaviour changed.
