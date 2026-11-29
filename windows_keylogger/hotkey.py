"""The global hotkey that toggles capture.

Binding a hotkey can fail — another application may already own the
combination — so a failure downgrades to "no hotkey" rather than preventing
the tool from starting.
"""

from __future__ import annotations

from collections.abc import Callable

__all__ = ["HotkeyController"]


class HotkeyController:
    """Binds a global hotkey that calls ``on_toggle`` when pressed."""

    def __init__(self, hotkey: str, on_toggle: Callable[[], None]) -> None:
        self.hotkey = hotkey
        self.on_toggle = on_toggle
        self._listener = None

    def start(self) -> bool:
        """Bind the hotkey. Returns ``False`` if it could not be bound."""
        try:
            from pynput import keyboard

            self._listener = keyboard.GlobalHotKeys({self.hotkey: self.on_toggle})
            self._listener.start()
        except Exception:
            self._listener = None
            return False
        return True

    def stop(self) -> None:
        """Release the hotkey. Never raises."""
        if self._listener is not None:
            try:
                self._listener.stop()
            except Exception:  # pragma: no cover - defensive shutdown
                pass
            self._listener = None
