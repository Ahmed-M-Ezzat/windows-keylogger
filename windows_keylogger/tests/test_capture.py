"""Tests for the pynput capture adapters.

The adapters are exercised with fake pynput-shaped objects, so the suite
runs with no input device attached and without ``pynput`` installed.
"""

from datetime import UTC, datetime

import pytest

from windows_keylogger.capture import CaptureController, describe_key
from windows_keylogger.events import MODIFIER_KEY_NAMES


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


FIXED_TIME = datetime(2026, 11, 28, 21, 40, 12, 123000, tzinfo=UTC)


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


def test_control_code_recovery_matches_real_pynput_objects():
    """A real pynput key code for ctrl+c must resolve to the letter.

    This is the shape the Windows backend actually delivers: a key code
    with a control character and a virtual-key code.
    """
    pynput = pytest.importorskip("pynput.keyboard")

    ctrl_c = pynput.KeyCode(vk=67, char="\x03")
    assert describe_key(ctrl_c) == (None, "c")


def test_every_real_pynput_modifier_is_recognised_as_a_modifier():
    """All twelve modifier keys must land in the modifier set.

    The exact reported name varies between pynput versions — ``Key.shift_l``
    reports the name ``shift`` — so the invariant that matters is that
    every modifier is recognised, not what it is called.
    """
    pynput = pytest.importorskip("pynput.keyboard")

    for name in (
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


# -- control codes ----------------------------------------------------------
#
# Windows reports a ctrl+letter combination as the *control code* for that
# letter ("\x03" for ctrl+c) rather than the letter itself.  Without the
# virtual-key code the letter is lost and the log shows "<CTRL>+" with
# nothing after the prefix.
#
# The keyboard layout decides what a key produces, so the tests below
# either stub the layout out -- to exercise the ASCII fallback -- or pin
# it -- to exercise the layout path.  Which character a virtual-key code
# really produces depends on the machine's layout, so no test may assume
# one.


@pytest.fixture
def no_layout(monkeypatch):
    """Pretend the keyboard layout cannot be read."""
    from windows_keylogger import win32_layout

    monkeypatch.setattr(win32_layout, "base_char", lambda vk: None)
    monkeypatch.setattr(win32_layout, "shifted_char", lambda vk: None)


def test_ctrl_letter_reports_the_letter_not_the_control_code(no_layout):
    assert describe_key(FakeKeyCode("\x03", vk=67)) == (None, "c")


def test_ctrl_letter_is_upper_case_when_shift_is_held(no_layout):
    assert describe_key(FakeKeyCode("\x03", vk=67), shift_pending=True) == (None, "C")


def test_ctrl_digit_reports_the_digit(no_layout):
    assert describe_key(FakeKeyCode("\x00", vk=50)) == (None, "2")


def test_control_code_without_a_virtual_key_falls_back_to_the_ctrl_encoding(no_layout):
    """Control codes 1-26 are the ctrl+letter encoding of A-Z."""
    assert describe_key(FakeKeyCode("\x03", vk=0)) == (None, "c")


def test_control_code_for_a_special_key_resolves_to_its_name():
    assert describe_key(FakeKeyCode("\x08", vk=8)) == ("backspace", None)
    assert describe_key(FakeKeyCode("\x09", vk=9)) == ("tab", None)


def test_unrecoverable_control_code_is_reported_as_unnamed(no_layout):
    """An unknown key code is named, never dropped and never written raw."""
    assert describe_key(FakeKeyCode("\x1b", vk=186)) == (None, None)


def test_the_layout_character_is_used_in_preference_to_the_ascii_code(monkeypatch):
    """The layout knows the real character, the ASCII code only guesses.

    On a layout where the US-C position types another letter, the layout
    is the only source that is right.
    """
    from windows_keylogger import win32_layout

    monkeypatch.setattr(win32_layout, "base_char", lambda vk: "v" if vk == 67 else None)
    assert describe_key(FakeKeyCode("\x03", vk=67)) == (None, "v")


def test_punctuation_under_a_modifier_uses_the_layout_character(monkeypatch):
    """Punctuation has no ASCII virtual-key code, so the layout decides.

    The virtual-key code for a punctuation key is the same physical
    position on every layout, but the character it produces is not, so
    the character has to come from the keyboard layout.
    """
    from windows_keylogger import win32_layout

    monkeypatch.setattr(
        win32_layout, "base_char", lambda vk: ";" if vk == 186 else None
    )
    assert describe_key(FakeKeyCode("\x1b", vk=186)) == (None, ";")


def test_punctuation_under_a_modifier_uses_the_shifted_character(monkeypatch):
    """With shift held, the shifted character is the one that was typed."""
    from windows_keylogger import win32_layout

    monkeypatch.setattr(
        win32_layout, "shifted_char", lambda vk: ":" if vk == 186 else None
    )
    assert describe_key(FakeKeyCode("\x1b", vk=186), shift_pending=True) == (None, ":")


def test_ctrl_punctuation_prefix_keeps_the_character(monkeypatch):
    from windows_keylogger import win32_layout

    monkeypatch.setattr(
        win32_layout, "base_char", lambda vk: "/" if vk == 191 else None
    )
    controller, events = make_controller()
    controller.on_press(FakeKey("ctrl_l"))
    controller.on_press(FakeKeyCode("\x1b", vk=191))
    assert len(events) == 1
    assert events[0].details["key"] == "<CTRL>+/"


def test_key_code_without_any_character_uses_the_layout(monkeypatch):
    """Windows reports a ctrl+punctuation combination with no character.

    The key code carries only a virtual-key code, so the layout is the
    only source for the character that was typed.
    """
    from windows_keylogger import win32_layout

    monkeypatch.setattr(
        win32_layout, "base_char", lambda vk: ";" if vk == 186 else None
    )
    assert describe_key(FakeKeyCode(None, vk=186)) == (None, ";")


def test_ctrl_punctuation_without_a_character_is_logged(monkeypatch):
    from windows_keylogger import win32_layout

    monkeypatch.setattr(
        win32_layout, "base_char", lambda vk: ";" if vk == 186 else None
    )
    controller, events = make_controller()
    controller.on_press(FakeKey("ctrl_l"))
    controller.on_press(FakeKeyCode(None, vk=186))
    assert len(events) == 1
    assert events[0].details["key"] == "<CTRL>+;"


def test_a_key_code_without_a_character_or_a_layout_stays_unnamed(no_layout):
    assert describe_key(FakeKeyCode(None, vk=186)) == (None, None)


def test_ctrl_prefix_keeps_the_letter():
    controller, events = make_controller()
    controller.on_press(FakeKey("ctrl_l"))
    controller.on_press(FakeKeyCode("\x03", vk=67))
    assert len(events) == 1
    assert events[0].details["key"] == "<CTRL>+c"


def test_ctrl_shift_prefix_keeps_the_letter():
    controller, events = make_controller()
    controller.on_press(FakeKey("ctrl_l"))
    controller.on_press(FakeKey("shift"))
    controller.on_press(FakeKeyCode("\x03", vk=67))
    assert len(events) == 1
    assert events[0].details["key"] == "<CTRL>+C"


def test_ctrl_special_key_keeps_the_key_name():
    controller, events = make_controller()
    controller.on_press(FakeKey("ctrl_l"))
    controller.on_press(FakeKeyCode("\x08", vk=8))
    assert len(events) == 1
    assert events[0].details["key"] == "<CTRL>+<BACKSPACE>"
