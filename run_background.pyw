"""Console-less launcher.

Double-click this file in Explorer to start the recorder with no console
window.  The system-tray icon remains as the visible indicator of capture.

This file lives at the repository root on purpose.  Python puts the
*script's own directory* on ``sys.path[0]``, so a launcher inside the
package directory would look for the ``windows_keylogger`` package in a
directory that does not contain it.  From the root, ``sys.path[0]`` holds
the package, so a double-click works straight from a clone.
"""

from windows_keylogger.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
