# Contributing

Thanks for helping improve this project.

## Setup

```bash
python -m pip install -e .
python -m pip install -r requirements.txt
```

## Running the tests

```bash
python -m pytest keylogger/tests -v
```

The suite runs headless — it needs no display, no input device, and no
system tray. Please keep it that way: tests that require a real desktop are
not acceptable.

## House rules

These are not preferences. They are the properties that make this project
publishable as an educational tool, and a change that breaks one will not be
merged.

1. **The no-network test must keep passing.** `keylogger/tests/test_no_network.py`
   scans every first-party module for `socket`, `ssl`, `urllib`, `http`,
   `requests`, `ftplib`, `smtplib`, `asyncio` and `subprocess`. If your change
   needs one of those, the change is out of scope.
2. **No concealment features.** No process hiding, no process-name spoofing,
   no antivirus evasion, no way to suppress the system-tray icon. See
   [SECURITY.md](SECURITY.md).
3. **The tray icon is mandatory.** There is no `--no-tray` flag and there
   will not be one.
4. **Tests first.** New behaviour needs a test that fails before the
   implementation exists.
5. **One responsibility per module.** `events.py` and `config.py` and
   `writer.py` stay free of third-party imports so they remain testable
   without a display.

## Commit messages

Short, imperative, and prefixed with a conventional type — for example
`feat: add scroll wheel logging` or `fix: expire stale modifier prefixes`.

## License

Contributions are accepted under the MIT license in [LICENSE](LICENSE).
