"""Tests for the Windows keyboard-layout character resolution.

The exact character a key produces depends on the machine's keyboard
layout, so these tests assert invariants that hold on every layout
rather than specific characters.
"""

import sys

import pytest

from windows_keylogger import win32_layout

pytestmark = pytest.mark.skipif(
    not sys.platform.startswith("win"),
    reason="the keyboard layout translation is Windows-only",
)


def test_punctuation_resolves_to_one_printable_character():
    """The layout decides what a punctuation key produces.

    Its virtual-key code is the same physical position on every layout,
    but the character it produces is not.
    """
    char = win32_layout.base_char(186)
    assert char is not None
    assert len(char) == 1
    assert char.isprintable()


def test_letters_resolve_to_one_printable_character():
    char = win32_layout.base_char(67)
    assert char is not None
    assert len(char) == 1
    assert char.isprintable()


def test_the_shifted_character_resolves_to_one_printable_character():
    char = win32_layout.shifted_char(186)
    assert char is not None
    assert len(char) == 1
    assert char.isprintable()


def test_the_base_character_ignores_the_held_shift_key():
    """The base character is what the key types with no modifier held."""
    assert win32_layout.base_char(191) != win32_layout.shifted_char(191) or (
        win32_layout.base_char(191).isalpha()
    )


def test_an_unknown_virtual_key_code_resolves_to_nothing():
    assert win32_layout.base_char(0xFFFF) is None
    assert win32_layout.shifted_char(0xFFFF) is None


def test_a_missing_virtual_key_code_resolves_to_nothing():
    assert win32_layout.base_char(None) is None
    assert win32_layout.shifted_char(None) is None
