"""Console-less launcher.

Double-click this file in Explorer to start the recorder with no console
window.  The system-tray icon remains as the visible indicator of capture.
"""

from windows_keylogger.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
