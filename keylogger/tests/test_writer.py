"""Tests for the thread-safe log writer and its size-triggered rotation."""

from datetime import datetime, timezone

from keylogger.events import Event
from keylogger.writer import LogWriter


def make_event(kind="KEY", details=None, second=12):
    return Event(
        timestamp=datetime(2026, 11, 28, 21, 40, second, 123000, tzinfo=timezone.utc),
        kind=kind,
        details=details if details is not None else {"key": "h"},
    )


def test_write_creates_file_and_appends_line(tmp_path):
    path = tmp_path / "keylog.log"
    with LogWriter(path) as writer:
        writer.write(make_event())
    assert path.exists()
    assert path.read_text(encoding="utf-8").count("\n") == 1


def test_write_appends_multiple_lines(tmp_path):
    path = tmp_path / "keylog.log"
    with LogWriter(path) as writer:
        writer.write(make_event(second=12))
        writer.write(make_event(second=13))
    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert lines[0].endswith("key=h")
    assert lines[1].endswith("key=h")


def test_parent_directory_is_created(tmp_path):
    path = tmp_path / "nested" / "deeper" / "keylog.log"
    with LogWriter(path) as writer:
        writer.write(make_event())
    assert path.exists()


def test_rotation_moves_file_to_dot_one(tmp_path):
    path = tmp_path / "keylog.log"
    with LogWriter(path, max_bytes=200, max_backups=3) as writer:
        for i in range(20):
            writer.write(make_event(details={"key": "x" * 20}, second=i % 60))
    backup = tmp_path / "keylog.log.1"
    assert backup.exists()
    assert path.exists()


def test_rotation_boundary_keeps_event_whole(tmp_path):
    path = tmp_path / "keylog.log"
    with LogWriter(path, max_bytes=120, max_backups=3) as writer:
        for i in range(20):
            writer.write(make_event(details={"key": "y" * 15}, second=i % 60))
    for candidate in [
        path,
        tmp_path / "keylog.log.1",
        tmp_path / "keylog.log.2",
        tmp_path / "keylog.log.3",
    ]:
        if candidate.exists():
            for line in candidate.read_text(encoding="utf-8").splitlines():
                assert line.count("  ") == 2
                assert line.endswith("key=" + "y" * 15)


def test_rotation_drops_oldest_backup_beyond_limit(tmp_path):
    path = tmp_path / "keylog.log"
    with LogWriter(path, max_bytes=120, max_backups=2) as writer:
        for i in range(60):
            writer.write(make_event(details={"key": "z" * 15}, second=i % 60))
    assert not (tmp_path / "keylog.log.3").exists()
    assert (tmp_path / "keylog.log.2").exists()


def test_rotation_keeps_newest_backup_as_dot_one(tmp_path):
    path = tmp_path / "keylog.log"
    with LogWriter(path, max_bytes=120, max_backups=5) as writer:
        for i in range(6):
            writer.write(make_event(details={"key": "q" * 15, "n": str(i)}, second=i % 60))
    newest = (tmp_path / "keylog.log.1").read_text(encoding="utf-8")
    older = (tmp_path / "keylog.log.2").read_text(encoding="utf-8")
    assert newest != older


def test_jsonl_format_writes_one_object_per_line(tmp_path):
    path = tmp_path / "keylog.log"
    with LogWriter(path, fmt="jsonl") as writer:
        writer.write(make_event())
    line = path.read_text(encoding="utf-8").strip()
    assert line.startswith('{"ts": ')
    assert '"kind": "KEY"' in line


def test_flush_interval_zero_flushes_every_write(tmp_path):
    path = tmp_path / "keylog.log"
    with LogWriter(path, flush_interval=0.0) as writer:
        writer.write(make_event())
        assert path.read_text(encoding="utf-8").count("\n") == 1


def test_positive_flush_interval_still_flushes_on_close(tmp_path):
    path = tmp_path / "keylog.log"
    writer = LogWriter(path, flush_interval=30.0)
    writer.write(make_event())
    writer.close()
    assert path.read_text(encoding="utf-8").count("\n") == 1


def test_close_is_idempotent(tmp_path):
    writer = LogWriter(tmp_path / "keylog.log")
    writer.close()
    writer.close()
