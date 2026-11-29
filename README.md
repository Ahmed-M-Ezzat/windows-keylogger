# Keylogger

A consent-based keyboard and mouse activity recorder for **authorized and
educational use**. It writes every key stroke and mouse click to a local text
file, runs in the background behind a system-tray icon, and ships with no
network code of any kind.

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

## Install

Python 3.11 or newer.

```bash
git clone <this-repository>
cd keylogger
python -m pip install -e .
```

Or, without installing:

```bash
python -m pip install -r requirements.txt
```

> **This project is not published on PyPI.** Unrelated packages already own
> the name `keylogger` there. Install it from a clone, as above.

## Usage

```bash
python -m keylogger
```

Or, once installed, via the console script:

```bash
keylogger-monitor
```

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
pythonw -m keylogger
```

…or double-click **`run_background.pyw`** in Explorer.

In both cases the tray icon is what tells you recording is happening:

- **Blue** — capturing.
- **Grey** — paused.

The tray menu offers **Pause/Resume**, **Open log file**, **Open log folder**
and **Quit**. The global hotkey `Ctrl+Alt+K` toggles pause/resume; if the
combination is already owned by another application, the tool warns and
carries on without it.

### Trying it safely

`--dry-run` prints what would be logged and writes nothing:

```bash
python -m keylogger --dry-run --duration 10
```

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

- Windows: `%LOCALAPPDATA%\Keylogger\keylog.log`
- Elsewhere: `~/.local/share/keylogger/keylog.log`

The log is rotated by size: when a write would push the file past
`max_bytes`, the current file becomes `keylog.log.1`, existing backups shift
down, and a fresh empty log is started. `.1` is always the most recent
backup.

## How to detect this tool

This section exists so you can write your own detection — and so you know
exactly what this project exposes. It ships no evasion, so every one of
these artifacts is present while it runs:

- A **system-tray icon** titled "Keylogger - capturing" (blue) or
  "Keylogger - paused" (grey).
- A **running process** — `python.exe keylogger` for a console run, or
  `pythonw.exe` for a background run, with the script path on the command
  line.
- A **log file** and its rotated backups at the configured path.
- A **global hotkey registration** for `Ctrl+Alt+K`.
- **A `.pyw` launcher** if the operator used `run_background.pyw`.

Any of these is enough to notice it. A detection that checks the process
command line for `keylogger`, or the presence of the log file, will catch it
immediately.

## Development

```bash
python -m pip install -r requirements.txt
python -m pytest keylogger/tests -v
```

The test suite runs headless: it needs no display, no input device, and no
system tray.

## License

MIT — see [LICENSE](LICENSE).
