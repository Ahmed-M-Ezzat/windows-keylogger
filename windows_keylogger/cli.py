"""The command-line entry point and the application wiring.

The tray icon is the tool's visible indicator and is always created.  There
is deliberately no ``--no-tray`` and no ``--no-console``: a console-less run
is started with ``pythonw -m windows_keylogger`` or by double-clicking
``run_background.pyw``, and in both cases the tray icon is what tells the
person at the keyboard that recording is happening.
"""

from __future__ import annotations

import argparse
import sys
import threading
from collections.abc import Callable
from dataclasses import replace
from datetime import datetime
from pathlib import Path

from windows_keylogger import __version__
from windows_keylogger.capture import CaptureController
from windows_keylogger.config import Config, ConfigError
from windows_keylogger.events import Event, format_event
from windows_keylogger.hotkey import HotkeyController
from windows_keylogger.tray import create_tray_icon, open_path, set_tray_state
from windows_keylogger.writer import LogWriter

__all__ = ["BANNER", "build_parser", "main"]

BANNER = """\
Windows Keylogger - consent-based input recorder
----------------------------------------
Capture is ACTIVE. Every key stroke and mouse click on this machine is
being recorded to the log file below.

This tool records everything typed on this machine, including any password.
Use it only on machines you own or are explicitly authorized to monitor.
Laws about recording input vary by jurisdiction.

  Log file    : {log_file}
  Pause / stop: {hotkey}
  Quit        : system tray icon -> Quit
"""


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser for the ``windows-keylogger`` command."""
    parser = argparse.ArgumentParser(
        prog="windows-keylogger",
        description=(
            "Record keyboard strokes and mouse click coordinates to a local "
            "log file. Runs in the background behind a system-tray icon."
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"windows-keylogger {__version__}",
    )
    parser.add_argument(
        "--config",
        help="path to a JSON configuration file",
    )
    parser.add_argument(
        "--log-file",
        help="path to the log file (overrides the configuration file)",
    )
    parser.add_argument(
        "--format",
        choices=["text", "jsonl"],
        help="log format (overrides the configuration file)",
    )
    parser.add_argument(
        "--duration",
        type=int,
        help="run for this many seconds, then exit",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print events to stdout instead of writing a log file",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="print extra diagnostics",
    )
    return parser


def main(
    argv: list[str] | None = None,
    *,
    tray_factory: Callable[..., object] | None = None,
    controller_factory: Callable[..., object] | None = None,
) -> int:
    """Run the recorder.

    ``tray_factory`` and ``controller_factory`` exist so that the wiring can
    be tested without a system tray or an input device; production code uses
    the real ones.
    """
    args = build_parser().parse_args(argv)

    try:
        config = Config.load(Path(args.config) if args.config else None)
    except ConfigError as exc:
        print(f"config error: {exc}", file=sys.stderr)
        return 1

    if args.log_file:
        config = replace(config, log_file=Path(args.log_file))
    if args.format:
        config = replace(config, log_format=args.format)

    log_file = config.resolved_log_file()
    writer: LogWriter | None = None

    if args.dry_run:

        def raw_sink(event: Event) -> None:
            print(format_event(event, config.log_format))
    else:
        writer = LogWriter(
            log_file,
            fmt=config.log_format,
            max_bytes=config.max_bytes,
            max_backups=config.max_backups,
            flush_interval=config.flush_interval,
        )
        raw_sink = writer.write

    # A log write can fail (disk full, permissions revoked, file locked).
    # pynput catches exceptions raised in a listener callback and simply
    # skips the event, so an unguarded sink would stop logging silently
    # while the tray still showed "active".  The guard keeps the tool
    # alive and reports the failure once, on stderr.
    write_failures = 0

    def sink(event: Event) -> None:
        nonlocal write_failures
        try:
            raw_sink(event)
        except Exception as exc:
            write_failures += 1
            if write_failures == 1:
                print(
                    f"error: could not write to the log file {log_file}: {exc}",
                    file=sys.stderr,
                )

    stop_event = threading.Event()
    state = {"capturing": True}
    tray_icon: object | None = None

    def emit(kind: str, details: dict[str, str] | None = None) -> None:
        sink(
            Event(
                timestamp=datetime.now().astimezone(),
                kind=kind,
                details=details or {},
            )
        )

    controller = (controller_factory or CaptureController)(
        sink, log_mouse_movement=config.log_mouse_movement
    )

    def toggle() -> None:
        capturing = not state["capturing"]
        state["capturing"] = capturing
        if capturing:
            controller.start()  # type: ignore[attr-defined]
            emit("RESUME")
            if tray_icon is not None:
                set_tray_state(tray_icon, True)
        else:
            controller.stop()  # type: ignore[attr-defined]
            emit("PAUSE")
            if tray_icon is not None:
                set_tray_state(tray_icon, False)

    def quit_app() -> None:
        state["capturing"] = False
        stop_event.set()

    try:
        tray_icon = (tray_factory or create_tray_icon)(
            on_toggle=toggle,
            on_quit=quit_app,
            on_open_log=lambda: open_path(log_file),
            on_open_folder=lambda: open_path(log_file.parent),
        )
    except Exception as exc:
        print(f"could not create the system tray icon: {exc}", file=sys.stderr)
        if writer is not None:
            writer.close()
        return 2

    hotkey = HotkeyController(config.hotkey, toggle)
    hotkey_bound = hotkey.start()
    if not hotkey_bound:
        print(
            f"warning: could not bind the hotkey {config.hotkey!r}; "
            "use the tray icon to pause and resume",
            file=sys.stderr,
        )
        emit("WARN", {"detail": "hotkey-unavailable"})

    tray_thread = threading.Thread(target=tray_icon.run, daemon=True)  # type: ignore[attr-defined]
    tray_thread.start()

    status = 0
    try:
        emit("START", {"log": str(log_file)})
        try:
            controller.start()  # type: ignore[attr-defined]
        except ImportError as exc:
            print(f"capture backend unavailable: {exc}", file=sys.stderr)
            return 2

        if not args.dry_run:
            print(BANNER.format(log_file=log_file, hotkey=config.hotkey))

        if args.duration is not None:
            stop_event.wait(max(0, args.duration))
        else:
            stop_event.wait()
    except KeyboardInterrupt:
        status = 130
    finally:
        emit("STOP")
        try:
            controller.stop()  # type: ignore[attr-defined]
        except Exception:  # pragma: no cover - defensive shutdown
            pass
        hotkey.stop()
        try:
            tray_icon.stop()  # type: ignore[attr-defined]
        except Exception:  # pragma: no cover - defensive shutdown
            pass
        if writer is not None:
            writer.close()

    if write_failures and status == 0:
        status = 1

    return status
