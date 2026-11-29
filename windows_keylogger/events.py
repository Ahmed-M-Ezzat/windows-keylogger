"""The log event model, its two renderings, and modifier-aware key naming.

This module is deliberately free of third-party imports: it knows nothing
about ``pynput``.  :mod:`windows_keylogger.capture` translates pynput objects into the
plain data this module works with, which keeps every rule about naming,
modifier composition and formatting testable without an input device.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime

__all__ = [
    "Event",
    "KeyState",
    "MODIFIER_KEY_NAMES",
    "SPECIAL_KEY_NAMES",
    "format_event",
    "format_json",
    "format_text",
    "format_timestamp",
    "key_display_name",
]


#: pynput key names that are treated as held modifiers.
MODIFIER_KEY_NAMES: frozenset[str] = frozenset(
    {
        "ctrl",
        "ctrl_l",
        "ctrl_r",
        "shift",
        "shift_l",
        "shift_r",
        "alt",
        "alt_l",
        "alt_r",
        "cmd",
        "cmd_l",
        "cmd_r",
    }
)

#: Which modifier family each pynput key name belongs to.
_MODIFIER_FAMILY: dict[str, str] = {
    "ctrl": "CTRL",
    "ctrl_l": "CTRL",
    "ctrl_r": "CTRL",
    "shift": "SHIFT",
    "shift_l": "SHIFT",
    "shift_r": "SHIFT",
    "alt": "ALT",
    "alt_l": "ALT",
    "alt_r": "ALT",
    "cmd": "CMD",
    "cmd_l": "CMD",
    "cmd_r": "CMD",
}

#: The order modifier families appear in a composed prefix.
_MODIFIER_ORDER: tuple[str, ...] = ("CTRL", "SHIFT", "ALT", "CMD")


def _build_special_key_names() -> dict[str, str]:
    names: dict[str, str] = {
        "enter": "<ENTER>",
        "tab": "<TAB>",
        "backspace": "<BACKSPACE>",
        "esc": "<ESC>",
        "space": "<SPACE>",
        "caps_lock": "<CAPS_LOCK>",
        "num_lock": "<NUM_LOCK>",
        "scroll_lock": "<SCROLL_LOCK>",
        "up": "<UP>",
        "down": "<DOWN>",
        "left": "<LEFT>",
        "right": "<RIGHT>",
        "home": "<HOME>",
        "end": "<END>",
        "page_up": "<PAGE_UP>",
        "page_down": "<PAGE_DOWN>",
        "insert": "<INSERT>",
        "delete": "<DELETE>",
        "print_screen": "<PRINT_SCREEN>",
        "pause": "<PAUSE>",
        "menu": "<MENU>",
    }
    for number in range(1, 25):
        names[f"f{number}"] = f"<F{number}>"
    for key_name, family in _MODIFIER_FAMILY.items():
        names[key_name] = (
            f"<{family}>"
            if not key_name.endswith(("_l", "_r"))
            else (f"<{key_name.upper()}>")
        )
    return names


#: Canonical display names for keys that have no printable character.
SPECIAL_KEY_NAMES: dict[str, str] = _build_special_key_names()


@dataclass(frozen=True)
class Event:
    """A single thing that happened, and everything needed to log it."""

    timestamp: datetime
    kind: str
    details: Mapping[str, str]

    def __post_init__(self) -> None:
        object.__setattr__(self, "details", dict(self.details))


def format_timestamp(ts: datetime) -> str:
    """Render a timestamp as ISO-8601 with milliseconds and an explicit offset.

    The caller supplies an aware datetime (normally ``datetime.now().astimezone()``);
    the offset is never inferred here, so a naive datetime is rendered without
    one rather than silently pretending to be UTC.
    """
    return ts.isoformat(timespec="milliseconds")


def format_text(event: Event) -> str:
    """Render an event as ``timestamp  KIND  key=value ...``."""
    details = " ".join(f"{name}={value}" for name, value in event.details.items())
    line = f"{format_timestamp(event.timestamp)}  {event.kind}  {details}"
    return line.rstrip(" ")


def format_json(event: Event) -> str:
    """Render an event as a single JSON object."""
    return json.dumps(
        {
            "ts": format_timestamp(event.timestamp),
            "kind": event.kind,
            "details": dict(event.details),
        }
    )


def format_event(event: Event, fmt: str) -> str:
    """Render an event in the named format (``"text"`` or ``"jsonl"``)."""
    if fmt == "text":
        return format_text(event)
    if fmt == "jsonl":
        return format_json(event)
    raise ValueError(f"unknown log format: {fmt!r}")


def _is_printable_char(char: str | None) -> bool:
    """True when ``char`` is a single printable, non-whitespace character.

    Control characters are not printable: the control codes a platform
    reports for ctrl+letter combinations are invisible, and writing one
    into the log would look like an empty key name.
    """
    return bool(char) and len(char) == 1 and not char.isspace() and char.isprintable()


def key_display_name(key_name: str | None, char: str | None) -> str:
    """Return the display name for a key.

    A printable character wins over the key name, because the character
    already carries any shift applied by the layout.  Keys with no printable
    character fall back to the canonical special-key table, then to an
    uppercased name, and finally to ``<UNNAMED>`` so that no input is ever
    silently dropped.
    """
    if char:
        if char == " ":
            return "<SPACE>"
        if _is_printable_char(char):
            return char
    if key_name in SPECIAL_KEY_NAMES:
        return SPECIAL_KEY_NAMES[key_name]
    if key_name:
        return f"<{key_name.upper()}>"
    return "<UNNAMED>"


class KeyState:
    """Tracks held modifiers and composes them into a key token.

    A modifier press on its own produces no token and no log line.  The
    pending modifiers are flushed as a prefix by the next non-modifier key,
    and are discarded when a modifier is released or when the timeout
    elapses, so a modifier that was tapped hours earlier never leaks into an
    unrelated keystroke.
    """

    def __init__(self, timeout_seconds: float = 2.0) -> None:
        self.timeout_seconds = timeout_seconds
        self._pending: set[str] = set()
        self._pending_since: float | None = None

    def pending(self) -> frozenset[str]:
        """Return the modifiers currently held and awaiting a key."""
        return frozenset(self._pending)

    def shift_pending(self) -> bool:
        """True when a shift-family modifier is waiting to prefix a key."""
        return any(_MODIFIER_FAMILY.get(name) == "SHIFT" for name in self._pending)

    def press(self, key_name: str | None, char: str | None, now: float) -> str | None:
        """Handle a key press, returning the token to log (or ``None``)."""
        if key_name in MODIFIER_KEY_NAMES:
            self._expire(now)
            if not self._pending:
                self._pending_since = now
            self._pending.add(key_name)
            return None

        self._expire(now)
        prefix = self._prefix(char)
        self._pending.clear()
        self._pending_since = None
        name = key_display_name(key_name, char)
        return f"{prefix}+{name}" if prefix else name

    def release(self, key_name: str | None) -> None:
        """Handle a key release, discarding any pending modifier set.

        Only a modifier that is actually in the pending set discards it.
        Releasing a modifier that was already flushed by an earlier key
        must not clear a set that has since been started by a different
        modifier.
        """
        if key_name in MODIFIER_KEY_NAMES and key_name in self._pending:
            self._pending.clear()
            self._pending_since = None

    def _expire(self, now: float) -> None:
        """Drop the pending set if it has been held longer than the timeout."""
        if not self._pending:
            return
        if (
            self._pending_since is not None
            and now - self._pending_since > self.timeout_seconds
        ):
            self._pending.clear()
            self._pending_since = None

    def _prefix(self, char: str | None) -> str:
        """Build the modifier prefix for the pending set.

        Shift is omitted when the key produced a printable character: the
        character already carries the shift, so repeating it would add noise
        without adding information.
        """
        families = {_MODIFIER_FAMILY[name] for name in self._pending}
        if _is_printable_char(char):
            families.discard("SHIFT")
        return "+".join(
            f"<{family}>" for family in _MODIFIER_ORDER if family in families
        )
