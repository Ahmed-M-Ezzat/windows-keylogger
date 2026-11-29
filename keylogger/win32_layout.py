"""Layout-aware character resolution for Windows virtual-key codes.

Windows reports a ctrl+letter combination as the *control code* for the
letter ("\\x03" for ctrl+c) instead of the letter itself, so the
character has to be recovered from the key's virtual-key code.  For the
letters and digits that code is the character's ASCII value, but for
punctuation the code is a keyboard position: the same physical key
produces a different character on every layout.  Those characters can
only be resolved by asking the operating system about the layout that
is actually in use.

The translation uses the documented Win32 calls -- ``MapVirtualKeyExW``
for the scan code and ``ToUnicodeEx`` for the character -- and the
result is cached per layout, so the hot path is a dictionary lookup and
the Win32 calls never run from inside the keyboard hook.

This module is Windows-only in effect: every entry point returns
``None`` on other platforms, and nothing here imports anything outside
the standard library.
"""

from __future__ import annotations

import ctypes

__all__ = ["base_char", "shifted_char"]


#: ``MapVirtualKeyEx`` translation mode: virtual key code to scan code.
_MAPVK_VK_TO_VSC = 0

#: Virtual-key code of the shift key, used to ask for the shifted variant.
_VK_SHIFT = 0x10

#: Virtual-key codes of every modifier.  They are cleared before a
#: translation, so the character is resolved as if no modifier was held.
_MODIFIER_VKS = (
    0x10,  # shift
    0xA0,  # left shift
    0xA1,  # right shift
    0x11,  # control
    0xA2,  # left control
    0xA3,  # right control
    0x12,  # alt
    0xA4,  # left alt
    0xA5,  # right alt
)

#: The highest virtual-key code Windows defines.
_MAX_VK = 0xFF

#: The characters of the active layout, keyed by virtual-key code.
#: Each entry is the pair ``(unshifted, shifted)``.
_table: dict[int, tuple[str | None, str | None]] = {}

#: The layout the cached table was built for.
_table_layout: int | None = None


def _user32():
    """Return the ``user32`` library, or ``None`` off Windows."""
    try:
        return ctypes.windll.user32
    except (AttributeError, OSError):
        return None


def _active_layout(user32) -> int | None:
    """Return the keyboard layout of the thread that owns the input."""
    try:
        thread_id = ctypes.windll.kernel32.GetCurrentThreadId()
        return int(user32.GetKeyboardLayout(thread_id))
    except Exception:
        return None


def _translate(user32, layout, vk, scan, state, out, *, shifted):
    """Translate one virtual-key code into the character it produces.

    The modifier state is cleared, and shift is set only for the shifted
    variant, so the result is the character the key would type on its
    own.
    """
    for index in _MODIFIER_VKS:
        state[index] = 0
    if shifted:
        state[_VK_SHIFT] = 0x80
    count = user32.ToUnicodeEx(
        vk, scan, ctypes.byref(state), ctypes.byref(out), len(out), 0, layout
    )
    if count < 0:
        # A dead key: read the key again to flush the dead-key state, so
        # that the next key is not composed with it.
        count = user32.ToUnicodeEx(
            vk, scan, ctypes.byref(state), ctypes.byref(out), len(out), 0, layout
        )
    if count <= 0:
        return None
    return out[0]


def _build_table(user32, layout) -> dict[int, tuple[str | None, str | None]]:
    """Build the character table for a layout."""
    state = (ctypes.c_ubyte * 256)()
    out = (ctypes.c_wchar * 8)()
    table: dict[int, tuple[str | None, str | None]] = {}
    for vk in range(_MAX_VK + 1):
        scan = user32.MapVirtualKeyExW(vk, _MAPVK_VK_TO_VSC, layout)
        if not scan:
            continue
        base = _translate(user32, layout, vk, scan, state, out, shifted=False)
        shifted = _translate(user32, layout, vk, scan, state, out, shifted=True)
        if base is not None or shifted is not None:
            table[vk] = (base, shifted)
    return table


def _table_for_layout() -> dict[int, tuple[str | None, str | None]]:
    """Return the character table, rebuilding it if the layout changed."""
    global _table, _table_layout
    user32 = _user32()
    if user32 is None:
        return {}
    layout = _active_layout(user32)
    if layout is None:
        return {}
    if layout != _table_layout:
        _table = _build_table(user32, layout)
        _table_layout = layout
    return _table


def _char_for(vk: int | None, *, shifted: bool) -> str | None:
    """Return the character a virtual-key code produces, if there is one."""
    if vk is None or not 0 <= vk <= _MAX_VK:
        return None
    entry = _table_for_layout().get(vk)
    if entry is None:
        return None
    char = entry[1] if shifted else entry[0]
    if not char or len(char) != 1 or not char.isprintable():
        return None
    return char


def base_char(vk: int | None) -> str | None:
    """Return the character a key types with no modifier held."""
    return _char_for(vk, shifted=False)


def shifted_char(vk: int | None) -> str | None:
    """Return the character a key types with shift held."""
    return _char_for(vk, shifted=True)
