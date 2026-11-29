"""Tests for the tray helpers.

``pystray`` is not imported at module level, so these tests run without the
third-party package installed.
"""

from windows_keylogger.tray import open_path


class FakePystray:
    """Stands in for the pystray module."""

    class Menu:
        SEPARATOR = object()

        def __init__(self, *items):
            self.items = items

        @staticmethod
        def MenuItem(text, action):
            return (text, action)

    @staticmethod
    def MenuItem(text, action):
        return (text, action)

    @staticmethod
    def Icon(name, **kwargs):
        return {"name": name, **kwargs}


def test_the_tray_icon_names_the_project(monkeypatch):
    import sys

    from windows_keylogger.tray import create_tray_icon

    monkeypatch.setitem(sys.modules, "pystray", FakePystray)
    icon = create_tray_icon(
        on_toggle=lambda: None,
        on_quit=lambda: None,
        on_open_log=lambda: None,
        on_open_folder=lambda: None,
    )
    assert icon["name"] == "windows-keylogger"
    assert icon["title"] == "Windows Keylogger - capturing"


def test_the_paused_tray_title_names_the_project():
    from windows_keylogger.tray import set_tray_state

    class FakeIcon:
        title = None
        icon = None

        def update_menu(self):
            pass

    fake = FakeIcon()
    set_tray_state(fake, active=False)
    assert fake.title == "Windows Keylogger - paused"


def test_open_path_does_not_raise_for_missing_file(tmp_path, monkeypatch):
    monkeypatch.setattr("os.startfile", lambda path: None, raising=False)
    open_path(tmp_path / "missing.log")


def test_open_path_swallows_os_errors(tmp_path, monkeypatch):
    def boom(path):
        raise OSError("no association")

    monkeypatch.setattr("os.startfile", boom, raising=False)
    open_path(tmp_path / "missing.log")
