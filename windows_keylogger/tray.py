"""The system-tray indicator.

The tray icon is the tool's visible indicator of running state and is never
suppressed.  ``pystray`` is imported lazily so that this module can be
imported — and tested — without the third-party package installed.
"""

from __future__ import annotations

import os
import sys
from collections.abc import Callable
from pathlib import Path

from windows_keylogger.icon import make_icon_image

__all__ = ["create_tray_icon", "open_path", "set_tray_state"]


def open_path(path: Path) -> None:
    """Open a file or folder with the platform's default handler.

    On Windows this uses ``os.startfile``.  Other platforms have no
    equivalent in the standard library that avoids a shell, and this project
    forbids ``subprocess``, so there the path is printed for the operator to
    open.  No shell command is ever constructed from a path.
    """
    path = Path(path)
    try:
        if os.name == "nt":
            os.startfile(str(path))  # type: ignore[attr-defined]
        else:
            print(f"open manually: {path}")
    except OSError as exc:
        print(f"could not open {path}: {exc}", file=sys.stderr)


def create_tray_icon(
    *,
    on_toggle: Callable[[], None],
    on_quit: Callable[[], None],
    on_open_log: Callable[[], None],
    on_open_folder: Callable[[], None],
) -> object:
    """Build the tray icon with its menu."""
    import pystray

    menu = pystray.Menu(
        pystray.MenuItem("Pause/Resume", on_toggle),
        pystray.MenuItem("Open log file", on_open_log),
        pystray.MenuItem("Open log folder", on_open_folder),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Quit", on_quit),
    )
    return pystray.Icon(
        "windows-keylogger",
        icon=make_icon_image(active=True),
        title="Windows Keylogger - capturing",
        menu=menu,
    )


def set_tray_state(icon: object, active: bool) -> None:
    """Update the tray icon to reflect the current capture state."""
    try:
        icon.icon = make_icon_image(active=active)  # type: ignore[attr-defined]
        icon.title = (  # type: ignore[attr-defined]
            "Windows Keylogger - capturing" if active else "Windows Keylogger - paused"
        )
        icon.update_menu()  # type: ignore[attr-defined]
    except Exception:  # pragma: no cover - a tray failure must not stop capture
        pass
