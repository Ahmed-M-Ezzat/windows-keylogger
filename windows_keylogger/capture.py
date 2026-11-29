"""Adapters that turn pynput input events into log events.

This module contains no policy of its own: naming and modifier composition
live in :mod:`windows_keylogger.events`.  ``pynput`` is imported lazily inside
:meth:`CaptureController.start`, so that importing this module — and running
its tests — works on a headless machine with no input device and without the
third-party package installed.
"""

from __future__ import annotations

import time
from datetime import datetime
from typing import Callable

from windows_keylogger.events import Event, KeyState

__all__ = ["CaptureController", "describe_button", "describe_key"]


#: Virtual-key codes that map to a printable ASCII character regardless of
#: the keyboard layout: the letters (0x41-0x5A), the digits (0x30-0x39) and
#: the numeric keypad (0x60-0x69).
_VK_LETTERS = range(0x41, 0x5B)
_VK_DIGITS = range(0x30, 0x3A)
_VK_KEYPAD_DIGITS = range(0x60, 0x6A)

#: Virtual-key codes for the keys that have a canonical display name.
_VK_KEY_NAMES: dict[int, str] = {
    8: "backspace",
    9: "tab",
    13: "enter",
    27: "esc",
    32: "space",
    33: "page_up",
    34: "page_down",
    35: "end",
    36: "home",
    37: "left",
    38: "up",
    39: "right",
    40: "down",
    45: "insert",
    46: "delete",
}


def _is_control_char(char: str | None) -> bool:
    """True for the control codes a platform reports instead of a character."""
    return bool(char) and len(char) == 1 and not char.isprintable()


def _layout_char(vk: int | None, *, shifted: bool) -> str | None:
    """Return the character a virtual-key code stands for on the layout.

    The keyboard layout decides what a punctuation key produces -- its
    virtual-key code is a physical position, not a character -- so the
    layout is consulted before the ASCII codes are assumed.
    """
    if vk is None:
        return None
    try:
        from windows_keylogger import win32_layout
    except Exception:  # pragma: no cover - the module is always present
        return None
    try:
        if shifted:
            return win32_layout.shifted_char(vk)
        return win32_layout.base_char(vk)
    except Exception:  # pragma: no cover - a layout failure must not stop logging
        return None


def _char_from_vk(vk: int | None) -> str | None:
    """Return the ASCII character a virtual-key code stands for, if any."""
    if vk is None:
        return None
    if vk in _VK_LETTERS:
        return chr(vk + 32)
    if vk in _VK_DIGITS or vk in _VK_KEYPAD_DIGITS:
        return chr(vk - 0x60 + 48) if vk in _VK_KEYPAD_DIGITS else chr(vk)
    return None


def _recover_control_code(
    key: object, char: str, *, shift_pending: bool
) -> tuple[str | None, str | None]:
    """Resolve a control code back to the key or character it stands for.

    Windows reports ctrl+letter combinations as the control code for the
    letter ("\\x03" for ctrl+c) instead of the letter itself, so the
    virtual-key code is used to recover what was actually typed.  A code
    that cannot be resolved returns no name and no character, which the
    event model renders as ``<UNNAMED>`` rather than dropping the input.
    """
    vk = getattr(key, "vk", None)
    name = _VK_KEY_NAMES.get(vk)
    if name is not None:
        return name, None

    # The layout knows the character for every key, punctuation included.
    letter = _layout_char(vk, shifted=shift_pending)
    if letter is None:
        letter = _char_from_vk(vk)
    if letter is None:
        # Control codes 1-26 are the ctrl+letter encoding of A-Z, which
        # survives even on a backend that reports no virtual-key code.
        code = ord(char)
        letter = chr(code + 64).lower() if 1 <= code <= 26 else None
    if letter is None:
        return None, None
    if shift_pending and letter.isalpha():
        letter = letter.upper()
    return None, letter


def describe_key(key: object, *, shift_pending: bool = False) -> tuple[str | None, str | None]:
    """Return ``(key_name, char)`` for a pynput key or key code.

    Duck-typing on attribute presence rather than ``isinstance`` keeps this
    independent of the pynput version and lets the tests drive it with
    lightweight fakes.

    A key code can arrive without any character: Windows reports a
    ctrl+punctuation combination that way.  The keyboard layout still
    knows what the key produces, so the character is taken from there.
    A control character is resolved the same way, because a platform
    that reports ctrl+letter combinations as control codes would
    otherwise lose the letter.  ``shift_pending`` reports whether a shift
    modifier is being held, which decides the case of a recovered
    character.
    """
    char = getattr(key, "char", None)
    if char is None:
        name = getattr(key, "name", None)
        if name is not None:
            return name, None
        vk = getattr(key, "vk", None)
        key_name = _VK_KEY_NAMES.get(vk)
        if key_name is not None:
            return key_name, None
        return None, _layout_char(vk, shifted=shift_pending)
    if not _is_control_char(char):
        return None, char
    return _recover_control_code(key, char, shift_pending=shift_pending)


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
        key_name, char = describe_key(
            key, shift_pending=self.key_state.shift_pending()
        )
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
