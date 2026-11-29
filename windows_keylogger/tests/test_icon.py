"""Tests for the runtime-rendered tray icon."""

from windows_keylogger.icon import ACTIVE_COLOR, PAUSED_COLOR, make_icon_image


def test_icon_image_has_requested_size():
    image = make_icon_image(active=True, size=32)
    assert image.size == (32, 32)


def test_icon_colors_differ_between_states():
    assert ACTIVE_COLOR != PAUSED_COLOR


def test_icon_rendering_does_not_raise():
    assert make_icon_image(active=False, size=64) is not None


def test_icon_image_is_rgba():
    assert make_icon_image(active=True, size=16).mode == "RGBA"
