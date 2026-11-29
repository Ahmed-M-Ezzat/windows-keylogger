"""The log writer: thread-safe appends with size-triggered rotation.

pynput delivers keyboard and mouse events on separate listener threads, so
every write is guarded by a lock.  Rotation happens *before* the write that
would push the file past its limit, which guarantees a single event never
straddles two files.
"""

from __future__ import annotations

import os
import threading
import time
from pathlib import Path

from windows_keylogger.events import Event, format_event

__all__ = ["LogWriter"]


def _restrict_to_owner(path: Path) -> None:
    """Best-effort removal of group/other access from a file.

    Only meaningful on POSIX; Windows uses ACLs and ``os.chmod`` there
    only toggles a read-only flag.  Failures are ignored: a restrictive
    mode that cannot be applied must not stop the tool from logging.
    """
    if os.name == "nt":
        return
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


class LogWriter:
    """Appends formatted events to a log file, rotating it when it grows."""

    def __init__(
        self,
        path: Path,
        fmt: str = "text",
        max_bytes: int = 10_485_760,
        max_backups: int = 5,
        flush_interval: float = 0.0,
    ) -> None:
        self.path = Path(path)
        self.fmt = fmt
        self.max_bytes = max_bytes
        self.max_backups = max_backups
        self.flush_interval = flush_interval
        self._lock = threading.Lock()
        self._handle = None
        self._last_flush = 0.0

    # -- lifecycle ----------------------------------------------------------

    def __enter__(self) -> "LogWriter":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def close(self) -> None:
        """Flush and close the log file. Safe to call more than once."""
        with self._lock:
            self._close_handle()

    def __del__(self) -> None:
        """Close the handle if the writer was dropped without close().

        During interpreter shutdown module globals may already be gone, so
        every failure here is swallowed: a destructor must never raise.
        """
        try:
            self.close()
        except Exception:
            pass

    # -- writing ------------------------------------------------------------

    def write(self, event: Event) -> None:
        """Append one event to the log."""
        payload = format_event(event, self.fmt) + "\n"
        encoded_size = len(payload.encode("utf-8"))
        with self._lock:
            self._ensure_open()
            if self._size() > 0 and self._size() + encoded_size > self.max_bytes:
                self._rotate()
            self._handle.write(payload)
            self._maybe_flush()

    # -- internals ----------------------------------------------------------

    def _ensure_open(self) -> None:
        if self._handle is None:
            # The log holds everything typed on the machine, including
            # passwords, so the directory is private to the owner.  The
            # mode is ignored on Windows, which has its own ACL model.
            self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            self._handle = open(self.path, "a", encoding="utf-8", newline="\n")
            _restrict_to_owner(self.path)

    def _close_handle(self) -> None:
        if self._handle is not None:
            try:
                self._handle.flush()
            finally:
                self._handle.close()
                self._handle = None

    def _size(self) -> int:
        if self._handle is None:
            return 0
        self._handle.flush()
        return self.path.stat().st_size if self.path.exists() else 0

    def _maybe_flush(self) -> None:
        now = time.monotonic()
        if self.flush_interval <= 0 or now - self._last_flush >= self.flush_interval:
            self._handle.flush()
            self._last_flush = now

    def _rotate(self) -> None:
        """Move the active file to ``.1`` and start a fresh one."""
        self._close_handle()
        if self.max_backups <= 0:
            self._handle = open(self.path, "w", encoding="utf-8", newline="\n")
            return

        oldest = self._backup_path(self.max_backups)
        if oldest.exists():
            oldest.unlink()
        for index in range(self.max_backups - 1, 0, -1):
            source = self._backup_path(index)
            if source.exists():
                os.replace(source, self._backup_path(index + 1))
        if self.path.exists():
            os.replace(self.path, self._backup_path(1))
        self._handle = open(self.path, "a", encoding="utf-8", newline="\n")

    def _backup_path(self, index: int) -> Path:
        return self.path.with_name(f"{self.path.name}.{index}")
