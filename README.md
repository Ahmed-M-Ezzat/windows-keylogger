# Windows Keylogger

A consent-based keyboard and mouse activity recorder for Windows, for
**authorized and educational use**, written to be **read** rather than hidden. It
records key strokes and clicks to a local file,
shows a system-tray icon for as long as it runs, and contains **no network code
of any kind**. It exists to teach how global input hooks work — not to spy.

---

## ⚠️ Consent and legal notice — read this first

**This tool records everything typed on the machine it runs on, including any
password.** Global input hooks cannot tell a password field from ordinary
text; that is a property of the technique, not a bug in this tool.

- Use it **only on machines you own**, or on machines where you have
  **explicit, documented authorization** to monitor input.
- **Recording input is illegal or heavily restricted in many jurisdictions**,
  including without a consent law that requires all parties to agree. If you
  are unsure whether you are permitted to record a given machine, get legal
  advice before running this.
- **Consent is not optional.** If the person using the machine has not been
  told that input is being recorded, this is the wrong tool. Do not use it.
- The log file is a **secret of the highest sensitivity**. It is excluded from
  version control by `.gitignore`; keep it that way.

**This project contains no concealment features, by design.** It does not
hide from Task Manager or Process Explorer, does not masquerade under another
process name, and does not attempt to defeat antivirus or EDR. Its tray icon
is always visible and always reflects whether capture is running. Removing
those properties turns it into spyware, and that is a modification the author
does not support — see [SECURITY.md](SECURITY.md).

## What it does not do

- No network access. The package contains no networking code at all, and a
  test enforces that on every build.
- No exfiltration, upload, or telemetry of any kind.
- No clipboard capture.
- No window-title capture.
- No credential-form scraping.
- No process hiding, no process-name spoofing, no autorun stealth.
- No admin rights required — and none should ever be.

## Requirements

- **Windows 10 or 11.**
- **Python 3.11 or newer.**
- About **20 MB** of free disk for the dependencies (16.4 MB measured).

No compiler, no driver, and no administrator rights are needed.

## Install

```bash
git clone https://github.com/Ahmed-M-Ezzat/windows-keylogger.git
cd windows-keylogger
python -m pip install -e .
```

> **This project is not published on PyPI.** The name is deliberately left
> unclaimed so that it stays available for the author to publish under their
> own terms later. Install it from a clone, as above.

If you only want to run the tool without the console script, install the
runtime dependencies alone:

```bash
python -m pip install -r requirements.txt
```

This installs the dependencies but **not** the package, so there is no
`windows-keylogger` command. `python -m windows_keylogger` still works, but
only from the repository root — the module is found through the package
directory next to you, not through an installed distribution.

## Quick start

Three commands, in order. Copy them verbatim.

1. **See it work without writing anything.** `--dry-run` prints the events it
   would record and creates no log file:

   ```bash
   windows-keylogger --dry-run --duration 10
   ```

2. **Record to the default log file** (`%LOCALAPPDATA%\WindowsKeylogger\keylog.log`):

   ```bash
   windows-keylogger
   ```

3. **Record for a minute to a file you choose, in JSON Lines**:

   ```bash
   windows-keylogger --log-file ./session.log --format jsonl --duration 60
   ```

A **system-tray icon** appears while the tool runs. It is the indicator of
running state: blue means capturing, grey means paused. The icon is never
suppressed.

## Usage

| Flag | Meaning |
| --- | --- |
| `--version` | Print the version and exit. |
| `--config PATH` | Load settings from a JSON file. |
| `--log-file PATH` | Write the log here. Overrides the configuration file. |
| `--format text\|jsonl` | Log format. Overrides the configuration file. |
| `--duration SECONDS` | Run for this long, then exit cleanly. |
| `--dry-run` | Print events to stdout instead of writing a log file. |
| `--verbose` | Print extra diagnostics. |

**There is no `--no-tray` and no `--no-console`.** The system-tray icon is the
tool's visible indicator of running state and is never suppressed. A
console-less run is started differently — see below.

Exit codes: `0` clean exit, `1` configuration error, `2` the capture backend
or the system tray was unavailable, `130` interrupted.

### Running in the background

Two ways to run with no console window:

```bash
pythonw -m windows_keylogger
```

…or double-click **`run_background.pyw`** in the repository root, in Explorer.

In both cases the tray icon is what tells you recording is happening:

- **Blue** — capturing.
- **Grey** — paused.

The tray menu offers **Pause/Resume**, **Open log file**, **Open log folder**
and **Quit**. The global hotkey `Ctrl+Alt+K` toggles pause/resume; if the
combination is already owned by another application, the tool warns and
carries on without it.

## Log format

Three columns separated by exactly two spaces — timestamp, event kind, and
space-separated `key=value` details:

```
2026-11-28T21:40:12.123-05:00  START  log=keylog.log
2026-11-28T21:40:12.456-05:00  KEY  <CTRL>+c
2026-11-28T21:40:13.556-05:00  CLICK  button=left x=1420 y=876
2026-11-28T21:40:14.001-05:00  SCROLL  dx=0 dy=-120
```

Timestamps are ISO-8601 with millisecond precision and an explicit local UTC
offset, so a log is unambiguous and comparable across machines.

Event kinds: `START`, `STOP`, `KEY`, `CLICK`, `SCROLL`, `MOVE` (only when
`log_mouse_movement` is enabled), `PAUSE`, `RESUME`, `WARN`.

Key names use angle brackets for keys with no printable character — `<ENTER>`,
`<TAB>`, `<BACKSPACE>`, `<ESC>`, `<SPACE>`, `<CTRL>`, `<SHIFT>`, `<ALT>`,
`<CMD>`, `<F1>`–`<F24>`, and so on. Held modifiers prefix the key that follows
them (`<CTRL>+c`). A modifier that is tapped and released on its own produces
no line, and a modifier held for more than two seconds expires, so it never
leaks into an unrelated keystroke.

The `--format jsonl` alternative writes one JSON object per line:

```json
{"ts": "2026-11-28T21:40:12.123-05:00", "kind": "KEY", "details": {"key": "<CTRL>+c"}}
```

## Configuration

Point `--config` at a JSON file, or place `config.json` beside the log.
Every key is optional; a missing file means "use the defaults". An invalid
value is an error, not a silent fallback — the tool refuses to start rather
than quietly logging somewhere you did not intend.

| Key | Type | Default | Meaning |
| --- | --- | --- | --- |
| `log_file` | string or `null` | `null` | Log path. `null` uses the platform default. |
| `log_format` | `"text"` or `"jsonl"` | `"text"` | Log format. |
| `log_mouse_movement` | boolean | `false` | Also record mouse movement. |
| `max_bytes` | integer ≥ 1 | `10485760` | Rotate the log at this size (10 MB). |
| `max_backups` | integer ≥ 0 | `5` | How many rotated logs to keep. |
| `hotkey` | string | `"<ctrl>+<alt>+k"` | Global hotkey that toggles pause. |
| `flush_interval` | number ≥ 0 | `0.0` | Seconds between flushes. `0` flushes every write. |

See [`config.example.json`](config.example.json).

### Where the log goes

- Windows: `%LOCALAPPDATA%\WindowsKeylogger\keylog.log`
- Elsewhere: `~/.local/share/windows-keylogger/keylog.log`

The log is rotated by size: when a write would push the file past
`max_bytes`, the current file becomes `keylog.log.1`, existing backups shift
down, and a fresh empty log is started. `.1` is always the most recent
backup.

## How the code works

The project is eleven small modules, each with one responsibility. Nine of
them carry the recorder's logic and are described below; `__init__.py` and
`__main__.py` are the package's entry points. Read the nine in this order
and you will understand the whole recorder.

### `capture.py` — from pynput events to log events

This is where `pynput` is turned into the project's own `Event` objects.
pynput delivers keyboard and mouse events on separate listener threads, so
the adapters are duck-typed: the tests fake pynput instead of installing it,
which is why the suite needs no display and no input device.

*Try this:* open `windows_keylogger/tests/test_capture.py`, find the fake key
object, and add a key of your own — the log token it produces is whatever
`describe_key` returns.

### `events.py` — modifier state and the key token

This module holds the state machine for held modifiers and renders the token
you see in the log. The canonical modifier order is **CTRL, SHIFT, ALT, CMD**,
so `<CTRL>+<SHIFT>+a` always reads the same way. A modifier tapped and
released alone produces nothing, and one held longer than two seconds
expires so it cannot leak into a later keystroke.

*Try this:* press Ctrl+Alt+Shift+K and predict the token before running the
tool. Then check the log and see whether you were right.

### `win32_layout.py` — what the key really means

Windows reports `Ctrl+letter` as the C0 control code (the same byte as
`Ctrl+C` sends to a terminal) and reports `Ctrl+punctuation` with no
character at all. So the raw key code is not enough: the module asks the
active keyboard layout through `MapVirtualKeyExW` and `ToUnicodeEx` what the
key actually produces, and recovers the character your layout maps it to.

*Try this:* run the tool on a non-US layout and press the key that types `;`.
The log shows the character your layout produces, not the US-layout one.

### `writer.py` — thread-safe appends with rotation

Every write is guarded by a lock, because the keyboard and mouse listeners
are separate threads. Rotation happens *before* the write that would push
the file past `max_bytes`, so a single event never straddles two files. On
POSIX the log is opened owner-only, because it holds everything typed on the
machine.

*Try this:* set `max_bytes` to `1024` in a configuration file and watch the
`.1` file appear beside the log.

### `tray.py` — the mandatory indicator

The tray icon is the tool's visible indicator of running state, and it is
never suppressed. `set_tray_state` swaps the image and the tooltip between
"capturing" and "paused", and every failure in it is swallowed — a tray
problem must never stop the capture.

*Try this:* read `set_tray_state` and predict the tooltip after a pause.

### `hotkey.py` — the global pause toggle

This module binds the global hotkey — `Ctrl+Alt+K` by default — that toggles
pause and resume from anywhere, without focusing the tray icon. Binding a
hotkey can fail, because another application may already own that
combination, and a failure here **downgrades to "no hotkey"** rather than
preventing the tool from starting: the recorder keeps running and says so in
the log. The `pynput` import happens inside `start`, not at module level, so
importing this module stays cheap and headless.

*Try this:* read `cli.py` where `HotkeyController.start()` is called, and
trace what happens when it returns `False` — the recorder must still start.

### `icon.py` — the tray icon image, drawn at runtime

The tray icon is drawn in code rather than shipped as a PNG. That keeps the
repository free of binary assets, and it makes the two visual states
trivially consistent: the same circle is drawn in blue while capture is
active and in grey while it is paused. The two colours are named constants
(`ACTIVE_COLOR`, `PAUSED_COLOR`), so the two states cannot drift apart.

*Try this:* call `make_icon_image(active=True)` and `make_icon_image(active=False)`
and compare the two colours.

### `config.py` — every value is validated

Every configuration value is checked when the file is read. An invalid value
is an **error**, never a silent fallback: a keylogger that quietly ignores a
bad `log_file` is worse than one that refuses to start. The error names the
offending value so you can see what to fix.

*Try this:* write `{"max_bytes": 0}` into a configuration file and read the
error message.

### `cli.py` — wiring the modules together

The CLI parses the arguments, loads the configuration, builds the writer, the
capture controller and the tray icon, and connects them. The tray and the
capture controller are *injected*, which is what makes the whole wiring
testable headless — the tests pass fakes where the real objects would go.

*Try this:* run `windows-keylogger --dry-run --duration 1` and read the
`START` and `STOP` lines around the events.

## How to detect this tool

This section exists so you can write your own detection — and so you know
exactly what this project exposes. It ships no evasion, so every one of
these artifacts is present while it runs:

- A **system-tray icon** titled "Windows Keylogger - capturing" (blue) or
  "Windows Keylogger - paused" (grey).
- A **running process** — `python.exe -m windows_keylogger` for a console
  run, or `pythonw.exe` for a background run, with the script path on the
  command line.
- A **log file** and its rotated backups at
  `%LOCALAPPDATA%\WindowsKeylogger\keylog.log`.
- A **global hotkey registration** for `Ctrl+Alt+K`.
- **A `.pyw` launcher** if the operator used `run_background.pyw` — in the
  repository root when running from a clone, or in the Python environment's
  `Scripts` directory when the package was pip-installed.

Any of these is enough to notice it. A detection that checks the process
command line for `windows_keylogger`, or the presence of the log file, will
catch it immediately.

## Troubleshooting

| Symptom | What it means |
| --- | --- |
| The tray icon does not appear | The run exited with code `2`. The console prints the reason — usually no interactive desktop session. |
| The log file is empty | The tool is paused: the tray icon is grey. Use the tray menu or `Ctrl+Alt+K` to resume. |
| `ModuleNotFoundError: No module named 'pynput'` | The dependencies are not installed. Run `python -m pip install -e .` in the project directory. |
| The hotkey does not work | Another application already owns `Ctrl+Alt+K`. The tool warns and carries on without it. |
| The log file is locked | The tool reports the write failure on stderr and keeps running. Close whatever else has the file open. |

## Legal and safety

- **Consent is not optional.** The people using the machine must be told that
  input is being recorded.
- **Recording input is restricted in many jurisdictions**, sometimes
  regardless of consent. Know your local law before you run this anywhere.
- **The log file is a secret of the highest sensitivity.** It contains every
  password typed on the machine. Keep it out of version control, out of
  shared folders, and off any machine you do not control.
- **No concealment.** This tool does not hide, and adding concealment would
  turn an educational project into spyware. Requests for it are declined —
  see [SECURITY.md](SECURITY.md).

## Contributing

```bash
python -m pip install -e ".[dev,lint]"
python -m pytest windows_keylogger/tests -v
ruff check .
```

The test suite runs headless: it needs no display, no input device, and no
system tray. Please keep it that way.

The house rules are not preferences — read
[CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request. In short:
tests first, no new runtime dependency without a reason, no networking code,
and **no concealment features** — no process hiding, no process-name
spoofing, no antivirus evasion, and no way to suppress the tray icon.

Security problems go to the private advisory form in
[SECURITY.md](SECURITY.md), not to a public issue.

## License

MIT — see [LICENSE](LICENSE).
