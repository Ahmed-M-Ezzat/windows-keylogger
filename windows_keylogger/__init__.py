"""Consent-based keyboard and mouse activity recorder.

Importing this package must not pull in ``pynput`` or ``pystray`` — those are
imported lazily by the modules that need them, so that ``import windows_keylogger``
stays cheap and works on a headless machine.
"""

__version__ = "1.0.0"

__all__ = ["__version__"]
