"""Tests for the pynput capture adapters.

The adapters are exercised with fake pynput-shaped objects, so the suite
runs with no input device attached and without ``pynput`` installed.
"""

from datetime import datetime, timezone

import pytest

from keylogger.capture import CaptureController, describe_key
from keylogger.events import MODIFIER_KEY_NAMES


class FakeKey:
    """Mimics pynput.keyboard.Key: an enum-like member with a .name."""

    def __init__(self, name):
        self.name = name


class FakeKeyCode:
    """Mimics pynput.keyboard.KeyCode: has .char and .vk, no .name."""

    def __init__(self, char, vk=0):
        self.char = char
        self.vk = vk


class FakeButton:
    """Mimics pynput.mouse.Button: an enum-like member with a .name."""

    def __init__(self, name):
        self.name = name


FIXED_TIME = datetime(2026, 11, 28, 21, 40, 12, 123000, tzinfo=timezone.utc)


def make_controller(**kwargs):
    events = []
    controller = CaptureController(
        sink=events.append,
        clock=lambda: FIXED_TIME,
        **kwargs,
    )
    return controller, events


def test_printable_key_produces_key_event():
    controller, events = make_controller()
    controller.on_press(FakeKeyCode("h"))
    assert len(events) == 1
    assert events[0].kind == "KEY"
    assert events[0].details["key"] == "h"


def test_special_key_uses_angle_bracket_name():
    controller, events = make_controller()
    controller.on_press(FakeKey("enter"))
    assert events[0].details["key"] == "<ENTER>"


def test_modifier_prefix_is_applied():
    controller, events = make_controller()
    controller.on_press(FakeKey("ctrl"))
    controller.on_press(FakeKeyCode("c"))
    assert len(events) == 1
    assert events[0].details["key"] == "<CTRL>+c"


def test_modifier_alone_emits_no_event():
    controller, events = make_controller()
    controller.on_press(FakeKey("ctrl"))
    assert events == []


def test_click_records_button_and_integer_coordinates():
    controller, events = make_controller()
    controller.on_click(1420.0, 876.0, FakeButton("left"), True)
    assert events[0].kind == "CLICK"
    assert events[0].details["button"] == "left"
    assert events[0].details["x"] == "1420"
    assert events[0].details["y"] == "876"


def test_click_release_is_not_logged():
    controller, events = make_controller()
    controller.on_click(10.0, 20.0, FakeButton("left"), False)
    assert events == []


def test_scroll_records_deltas():
    controller, events = make_controller()
    controller.on_scroll(0, 0, 0, -120)
    assert events[0].kind == "SCROLL"
    assert events[0].details["dy"] == "-120"


def test_mouse_movement_is_ignored_by_default():
    controller, events = make_controller()
    controller.on_move(5, 6)
    assert events == []


def test_mouse_movement_is_logged_when_enabled():
    controller, events = make_controller(log_mouse_movement=True)
    controller.on_move(5, 6)
    assert events[0].kind == "MOVE"
    assert events[0].details["x"] == "5"


def test_event_timestamp_comes_from_the_clock():
    controller, events = make_controller()
    controller.on_press(FakeKeyCode("h"))
    assert events[0].timestamp == FIXED_TIME


def test_stop_is_safe_before_start():
    controller, _ = make_controller()
    controller.stop()


def test_describe_key_matches_real_pynput_objects():
    """The duck-typing must agree with the real pynput classes.

    Skipped when pynput is not installed, so the suite still runs
    headless on a machine without the runtime dependencies.
    """
    pynput = pytest.importorskip("pynput.keyboard")

    assert describe_key(pynput.Key.ctrl) == ("ctrl", None)
    assert describe_key(pynput.Key.ctrl_l) == ("ctrl_l", None)
    assert describe_key(pynput.Key.tab) == ("tab", None)
    assert describe_key(pynput.KeyCode.from_char("a")) == (None, "a")


def test_every_real_pynput_modifier_is_recognised_as_a_modifier():
    """All twelve modifier keys must land in the modifier set.

    The exact reported name varies between pynput versions — ``Key.shift_l``
    reports the name ``shift`` — so the invariant that matters is that
    every modifier is recognised, not what it is called.
    """
    pynput = pytest.importorskip("pynput.keyboard")

    for name in (
        "ctrl", "ctrl_l", "ctrl_r",
        "shift", "shift_l", "shift_r",
        "alt", "alt_l", "alt_r",
        "cmd", "cmd_l", "cmd_r",
    ):
        member = getattr(pynput.Key, name, None)
        if member is None:
            continue
        key_name, char = describe_key(member)
        assert char is None, f"{name} unexpectedly reported a character"
        assert key_name in MODIFIER_KEY_NAMES, f"{name} is not recognised as a modifier"


def test_modifier_release_drops_pending_prefix():
    """If a modifier is released before the next key, the prefix is dropped."""
    controller, events = make_controller()
    controller.on_press(FakeKey("ctrl"))
    controller.on_release(FakeKey("ctrl"))
    controller.on_press(FakeKeyCode("c"))
    assert len(events) == 1
    assert events[0].details["key"] == "c"


def test_modifier_release_drops_pending_prefix():
    """If a modifier is released before the next key, the prefix is dropped."""
    controller, events = make_controller()
    controller.on_press(FakeKey("ctrl"))
    controller.on_release(FakeKey("ctrl"))  # <-- this is the new handler
    controller.on_press(FakeKeyCode("c"))
    assert len(events) == 1
    assert events[0].details["key"] == "c"
