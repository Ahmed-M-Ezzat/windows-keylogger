"""Tests for the command-line interface and the application wiring."""

from datetime import UTC, datetime

import pytest

from windows_keylogger.cli import build_parser, main
from windows_keylogger.events import Event


class FakeTrayIcon:
    """Stands in for a pystray.Icon."""

    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.stopped = False
        self.titles = []

    def run(self):
        return None

    def stop(self):
        self.stopped = True

    def update_menu(self):
        pass


class FakeController:
    """Stands in for a CaptureController, emitting one key event on start."""

    def __init__(self, sink, *, log_mouse_movement=False):
        self.sink = sink
        self.log_mouse_movement = log_mouse_movement
        self.started = False
        self.start_count = 0

    def start(self):
        self.started = True
        self.start_count += 1
        self.sink(
            Event(
                timestamp=datetime(2026, 11, 28, 21, 40, 12, tzinfo=UTC),
                kind="KEY",
                details={"key": "h"},
            )
        )

    def stop(self):
        self.started = False


@pytest.fixture
def fakes():
    """Return (tray_factory, controller_factory) recording what was built."""
    trays = []
    controllers = []

    def tray_factory(**kwargs):
        icon = FakeTrayIcon(**kwargs)
        trays.append(icon)
        return icon

    def controller_factory(sink, *, log_mouse_movement=False):
        controller = FakeController(sink, log_mouse_movement=log_mouse_movement)
        controllers.append(controller)
        return controller

    return tray_factory, controller_factory, trays, controllers


def test_parser_supports_documented_flags():
    parser = build_parser()
    args = parser.parse_args(
        [
            "--config",
            "c.json",
            "--log-file",
            "o.log",
            "--format",
            "jsonl",
            "--duration",
            "5",
            "--dry-run",
            "--verbose",
        ]
    )
    assert args.config == "c.json"
    assert args.log_file == "o.log"
    assert args.format == "jsonl"
    assert args.duration == 5
    assert args.dry_run is True
    assert args.verbose is True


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


def test_parser_has_no_no_tray_flag():
    parser = build_parser()
    with pytest.raises(SystemExit):
        parser.parse_args(["--no-tray"])


def test_parser_has_no_no_console_flag():
    parser = build_parser()
    with pytest.raises(SystemExit):
        parser.parse_args(["--no-console"])


def test_invalid_format_is_rejected():
    parser = build_parser()
    with pytest.raises(SystemExit):
        parser.parse_args(["--format", "yaml"])


def test_main_returns_one_on_bad_config(tmp_path):
    bad = tmp_path / "config.json"
    bad.write_text('{"max_bytes": "nope"}')
    assert main(["--config", str(bad)]) == 1


def test_main_dry_run_returns_zero(fakes):
    tray_factory, controller_factory, _, _ = fakes
    status = main(
        ["--dry-run", "--duration", "0"],
        tray_factory=tray_factory,
        controller_factory=controller_factory,
    )
    assert status == 0


def test_main_always_creates_the_tray_icon(fakes):
    tray_factory, controller_factory, trays, _ = fakes
    main(
        ["--dry-run", "--duration", "0"],
        tray_factory=tray_factory,
        controller_factory=controller_factory,
    )
    assert len(trays) == 1


def test_main_returns_two_when_the_tray_cannot_be_created(fakes):
    _, controller_factory, _, _ = fakes

    def broken_tray_factory(**kwargs):
        raise RuntimeError("no system tray")

    status = main(
        ["--dry-run", "--duration", "0"],
        tray_factory=broken_tray_factory,
        controller_factory=controller_factory,
    )
    assert status == 2


def test_main_writes_events_to_the_log_file(tmp_path, fakes):
    tray_factory, controller_factory, _, _ = fakes
    log_file = tmp_path / "out" / "keylog.log"
    status = main(
        ["--log-file", str(log_file), "--duration", "0"],
        tray_factory=tray_factory,
        controller_factory=controller_factory,
    )
    assert status == 0
    contents = log_file.read_text(encoding="utf-8")
    lines = contents.splitlines()
    assert "key=h" in contents
    assert any("  START  log=" in line for line in lines)
    assert any(line.endswith("  STOP") for line in lines)


def test_main_writes_jsonl_when_requested(tmp_path, fakes):
    tray_factory, controller_factory, _, _ = fakes
    log_file = tmp_path / "keylog.log"
    main(
        ["--log-file", str(log_file), "--format", "jsonl", "--duration", "0"],
        tray_factory=tray_factory,
        controller_factory=controller_factory,
    )
    lines = [line for line in log_file.read_text(encoding="utf-8").splitlines() if line]
    assert all(line.startswith('{"ts": ') for line in lines)


def test_main_stops_the_tray_and_controller_on_exit(fakes):
    tray_factory, controller_factory, trays, controllers = fakes
    main(
        ["--dry-run", "--duration", "0"],
        tray_factory=tray_factory,
        controller_factory=controller_factory,
    )
    assert trays[0].stopped is True
    assert controllers[0].started is False


def test_main_reports_a_failing_log_sink(tmp_path, fakes, capsys, monkeypatch):
    """A log write that fails must be reported, not silently swallowed.

    A monitoring tool that loses every line while the tray still shows
    "active" is worse than one that stops: the operator believes they are
    being recorded when they are not.
    """
    from windows_keylogger import cli

    tray_factory, controller_factory, _, _ = fakes

    def failing_write(self, event):
        raise OSError("disk is full")

    monkeypatch.setattr(cli.LogWriter, "write", failing_write)

    status = main(
        ["--log-file", str(tmp_path / "keylog.log"), "--duration", "0"],
        tray_factory=tray_factory,
        controller_factory=controller_factory,
    )
    captured = capsys.readouterr()
    assert "disk is full" in captured.err
    assert status != 0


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
