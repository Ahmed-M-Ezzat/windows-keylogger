"""Tests for the event model, log formatting, and modifier-aware key naming."""

from datetime import datetime, timezone

import pytest

from windows_keylogger.events import (
    Event,
    KeyState,
    format_event,
    format_json,
    format_text,
    format_timestamp,
    key_display_name,
)


def ts(second=12, millisecond=123000):
    return datetime(2026, 11, 28, 21, 40, second, millisecond, tzinfo=timezone.utc)


def test_format_timestamp_includes_local_offset_and_milliseconds():
    assert format_timestamp(ts()) == "2026-11-28T21:40:12.123+00:00"


def test_format_text_uses_two_spaces_between_three_columns():
    event = Event(timestamp=ts(), kind="KEY", details={"key": "h"})
    assert format_text(event) == "2026-11-28T21:40:12.123+00:00  KEY  key=h"


def test_format_text_renders_multiple_details_in_order():
    event = Event(
        timestamp=ts(second=13, millisecond=556000),
        kind="CLICK",
        details={"button": "left", "x": "1420", "y": "876"},
    )
    assert format_text(event) == (
        "2026-11-28T21:40:13.556+00:00  CLICK  button=left x=1420 y=876"
    )


def test_format_text_without_details_ends_after_the_kind():
    event = Event(timestamp=ts(), kind="START", details={})
    assert format_text(event) == "2026-11-28T21:40:12.123+00:00  START"


def test_format_json_is_one_object_with_nested_details():
    event = Event(timestamp=ts(), kind="KEY", details={"key": "<CTRL>+c"})
    assert format_json(event) == (
        '{"ts": "2026-11-28T21:40:12.123+00:00", "kind": "KEY", '
        '"details": {"key": "<CTRL>+c"}}'
    )


def test_format_event_dispatches_on_format_name():
    event = Event(timestamp=ts(), kind="KEY", details={"key": "h"})
    assert format_event(event, "text") == format_text(event)
    assert format_event(event, "jsonl") == format_json(event)


def test_format_event_rejects_unknown_format():
    event = Event(timestamp=ts(), kind="KEY", details={})
    with pytest.raises(ValueError):
        format_event(event, "yaml")


def test_key_display_name_prefers_printable_character():
    assert key_display_name("a", "a") == "a"


def test_key_display_name_uses_special_key_table():
    assert key_display_name("enter", None) == "<ENTER>"
    assert key_display_name("tab", None) == "<TAB>"
    assert key_display_name("backspace", None) == "<BACKSPACE>"
    assert key_display_name("esc", None) == "<ESC>"
    assert key_display_name("space", None) == "<SPACE>"
    assert key_display_name("f5", None) == "<F5>"
    assert key_display_name("page_up", None) == "<PAGE_UP>"


def test_key_display_name_falls_back_to_uppercased_name():
    assert key_display_name("media_play", None) == "<MEDIA_PLAY>"


def test_key_display_name_never_returns_empty_string():
    assert key_display_name(None, None) == "<UNNAMED>"


def test_key_display_name_rejects_control_characters():
    """A control code is invisible, so it must never become a display name.

    Windows reports ctrl+letter combinations as the control code for the
    letter (``"\\x03"`` for ctrl+c).  Writing that byte into the log would
    look like an empty key name, so it is not a printable character.
    """
    assert key_display_name(None, "\x03") == "<UNNAMED>"
    assert key_display_name(None, "\x1b") == "<UNNAMED>"
    assert key_display_name(None, "\t") == "<UNNAMED>"


def test_shift_pending_reports_a_held_shift_modifier():
    state = KeyState()
    assert state.shift_pending() is False
    state.press("shift_l", None, now=0.0)
    assert state.shift_pending() is True
    state.press("ctrl_l", None, now=0.1)
    assert state.shift_pending() is True
    state.press("s", "S", now=0.2)
    assert state.shift_pending() is False


def test_modifier_alone_produces_no_token():
    state = KeyState()
    assert state.press("ctrl", None, now=0.0) is None


def test_modifier_prefixes_the_next_key():
    state = KeyState()
    state.press("ctrl", None, now=0.0)
    assert state.press("c", "c", now=0.5) == "<CTRL>+c"


def test_modifier_released_before_key_drops_the_prefix():
    state = KeyState()
    state.press("ctrl", None, now=0.0)
    state.release("ctrl")
    assert state.press("c", "c", now=0.5) == "c"


def test_releasing_a_modifier_not_in_the_set_keeps_the_prefix():
    """A release only discards the set if that modifier is in it.

    Holding ctrl, typing ``c`` (which flushes and clears the set), then
    pressing alt and releasing ctrl must still yield ``<ALT>+s``.
    """
    state = KeyState()
    state.press("ctrl", None, now=0.0)
    assert state.press("c", "c", now=0.1) == "<CTRL>+c"
    state.press("alt", None, now=0.2)
    state.release("ctrl")
    assert state.press("s", "s", now=0.3) == "<ALT>+s"


def test_modifier_prefix_expires_after_timeout():
    state = KeyState(timeout_seconds=2.0)
    state.press("ctrl", None, now=0.0)
    assert state.press("c", "c", now=5.0) == "c"


def test_two_modifiers_compose_in_canonical_order():
    state = KeyState()
    state.press("ctrl", None, now=0.0)
    state.press("shift", None, now=0.1)
    assert state.press("s", "S", now=0.2) == "<CTRL>+S"


def test_shift_is_kept_for_special_keys():
    state = KeyState()
    state.press("shift", None, now=0.1)
    assert state.press("tab", None, now=0.2) == "<SHIFT>+<TAB>"


def test_repeating_the_same_modifier_is_idempotent():
    state = KeyState()
    state.press("ctrl", None, now=0.0)
    state.press("ctrl", None, now=0.1)
    assert state.press("c", "c", now=0.2) == "<CTRL>+c"


def test_pending_set_is_cleared_after_flush():
    state = KeyState()
    state.press("ctrl", None, now=0.0)
    state.press("c", "c", now=0.1)
    assert state.pending() == frozenset()
