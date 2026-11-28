"""Adapters that turn pynput input events into log events.

This module contains no policy of its own: naming and modifier composition
live in :mod:`keylogger.events`.  ``pynput`` is imported lazily inside
:meth:`CaptureController.start`, so that importing this module — and running
its tests — works on a headless machine with no input device and without the
third-party package installed.
"""

from __future__ import annotations

import time
from datetime import datetime
from typing import Callable

from keylogger.events import Event, KeyState

__all__ = ["CaptureController", "describe_button", "describe_key"]


def describe_key(key: object) -> tuple[str | None, str | None]:
    """Return ``(key_name, char)`` for a pynput key or key code.

    Duck-typing on attribute presence rather than ``isinstance`` keeps this
    independent of the pynput version and lets the tests drive it with
    lightweight fakes.
    """
    char = getattr(key, "char", None)
    if char is not None:
        return None, char
    return getattr(key, "name", None), None


def describe_button(button: object) -> str:
    """Return the lowercased name of a pynput mouse button."""
    return str(getattr(button, "name", button)).lower()


class CaptureController:
    """Feeds input events from pynput into a sink callable."""

    def __init__(
        self,
        sink: Callable[[Event], None],
        *,
        log_mouse_movement: bool = False,
        clock: Callable[[], datetime] | None = None,
        key_state: KeyState | None = None,
    ) -> None:
        self.sink = sink
        self.log_mouse_movement = log_mouse_movement
        self.clock = clock or (lambda: datetime.now().astimezone())
        self.key_state = key_state if key_state is not None else KeyState()
        self._listeners: list[object] = []

    # -- lifecycle ----------------------------------------------------------

    def start(self) -> None:
        """Start the keyboard and mouse listeners."""
        from pynput import keyboard, mouse

        keyboard_listener = keyboard.Listener(
            on_press=self.on_press,
            on_release=self.on_release,
        )
        mouse_listener = mouse.Listener(
            on_click=self.on_click,
            on_scroll=self.on_scroll,
            on_move=self.on_move,
        )
        self._listeners = [keyboard_listener, mouse_listener]
        for listener in self._listeners:
            listener.start()

    def stop(self) -> None:
        """Stop the listeners. Never raises, so shutdown is always clean."""
        for listener in self._listeners:
            try:
                listener.stop()
            except Exception:  # pragma: no cover - defensive shutdown
                pass
        self._listeners = []

    # -- event handlers -----------------------------------------------------

    def on_press(self, key: object) -> None:
        """Handle a key press."""
        key_name, char = describe_key(key)
        token = self.key_state.press(key_name, char, time.monotonic())
        if token is not None:
            self._emit("KEY", {"key": token})

    def on_release(self, key: object) -> None:
        """Handle a key release.

        Releasing a modifier discards the pending modifier set, so a
        modifier that was tapped and let go never prefixes a later
        keystroke.
        """
        key_name, _ = describe_key(key)
        self.key_state.release(key_name)

    def on_click(self, x: float, y: float, button: object, pressed: bool) -> None:
        """Handle a mouse click; only the press is logged."""
        if not pressed:
            return
        self._emit(
            "CLICK",
            {
                "button": describe_button(button),
                "x": str(int(x)),
                "y": str(int(y)),
            },
        )

    def on_scroll(self, x: float, y: float, dx: float, dy: float) -> None:
        """Handle a scroll wheel movement."""
        self._emit("SCROLL", {"dx": str(int(dx)), "dy": str(int(dy))})

    def on_move(self, x: float, y: float) -> None:
        """Handle mouse movement, which is off unless explicitly enabled."""
        if not self.log_mouse_movement:
            return
        self._emit("MOVE", {"x": str(int(x)), "y": str(int(y))})

    # -- internals ----------------------------------------------------------

    def _emit(self, kind: str, details: dict[str, str]) -> None:
        self.sink(Event(timestamp=self.clock(), kind=kind, details=details))
