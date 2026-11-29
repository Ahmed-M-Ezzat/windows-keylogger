"""Tests for the tray helpers.

``pystray`` is not imported at module level, so these tests run without the
third-party package installed.
"""

from windows_keylogger.tray import open_path


def test_open_path_does_not_raise_for_missing_file(tmp_path, monkeypatch):
    monkeypatch.setattr("os.startfile", lambda path: None, raising=False)
    open_path(tmp_path / "missing.log")


def test_open_path_swallows_os_errors(tmp_path, monkeypatch):
    def boom(path):
        raise OSError("no association")

    monkeypatch.setattr("os.startfile", boom, raising=False)
    open_path(tmp_path / "missing.log")
