"""Configuration loading and validation.

Configuration is a small JSON file.  Every field is optional; a missing file
means "use the defaults", and an invalid value is an error rather than a
silent fallback, because a keylogger that quietly ignores a bad ``log_file``
is worse than one that refuses to start.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

__all__ = ["Config", "ConfigError", "default_log_dir"]

#: The log formats the writer understands.
VALID_LOG_FORMATS = ("text", "jsonl")


class ConfigError(Exception):
    """Raised when a configuration file cannot be read or is invalid."""


@dataclass(frozen=True)
class Config:
    """The complete set of knobs the tool exposes."""

    log_file: Path | None = None
    log_format: str = "text"
    log_mouse_movement: bool = False
    max_bytes: int = 10_485_760
    max_backups: int = 5
    hotkey: str = "<ctrl>+<alt>+k"
    flush_interval: float = 0.0

    @classmethod
    def load(cls, path: Path | None) -> Config:
        """Load configuration from ``path``, falling back to the defaults.

        A missing file is not an error — it means the operator never
        configured anything.  A file that exists but cannot be parsed, or
        that holds an invalid value, raises :class:`ConfigError`.
        """
        if path is None:
            return cls()
        path = Path(path)
        if not path.exists():
            return cls()

        try:
            raw = path.read_text(encoding="utf-8")
        except OSError as exc:
            raise ConfigError(f"could not read config {path}: {exc}") from exc

        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ConfigError(f"config {path} is not valid JSON: {exc}") from exc

        if not isinstance(data, dict):
            raise ConfigError(f"config {path} must contain a JSON object")

        values = {
            "log_file": cls._validate_log_file(data.get("log_file"), path),
            "log_format": cls._validate_log_format(data.get("log_format")),
            "log_mouse_movement": cls._validate_bool(
                data.get("log_mouse_movement"), "log_mouse_movement"
            ),
            "max_bytes": cls._validate_int(
                data.get("max_bytes"), "max_bytes", minimum=1
            ),
            "max_backups": cls._validate_int(
                data.get("max_backups"), "max_backups", minimum=0
            ),
            "hotkey": cls._validate_str(data.get("hotkey"), "hotkey"),
            "flush_interval": cls._validate_number(
                data.get("flush_interval"), "flush_interval", minimum=0.0
            ),
        }
        return cls(**values)

    def resolved_log_file(self) -> Path:
        """Return the log file path, falling back to the platform default."""
        if self.log_file is not None:
            return self.log_file
        return default_log_dir() / "keylog.log"

    # -- validation helpers -------------------------------------------------

    @staticmethod
    def _validate_log_file(value: object, source: Path) -> Path | None:
        if value is None:
            return None
        if not isinstance(value, str):
            raise ConfigError(f"config {source}: log_file must be a string")
        return Path(value)

    @staticmethod
    def _validate_log_format(value: object) -> str:
        if value is None:
            return "text"
        if not isinstance(value, str):
            raise ConfigError("log_format must be a string")
        if value not in VALID_LOG_FORMATS:
            raise ConfigError(
                f"log_format must be one of {', '.join(VALID_LOG_FORMATS)}"
                f", got {value!r}"
            )
        return value

    @staticmethod
    def _validate_bool(value: object, name: str) -> bool:
        if value is None:
            return False
        if not isinstance(value, bool):
            raise ConfigError(f"{name} must be true or false, got {value!r}")
        return value

    @staticmethod
    def _validate_int(value: object, name: str, minimum: int) -> int:
        if value is None:
            return Config.__dataclass_fields__[name].default  # type: ignore[attr-defined]
        if isinstance(value, bool) or not isinstance(value, int):
            raise ConfigError(f"{name} must be an integer, got {value!r}")
        if value < minimum:
            raise ConfigError(f"{name} must be >= {minimum}, got {value!r}")
        return value

    @staticmethod
    def _validate_str(value: object, name: str) -> str:
        if value is None:
            return Config.__dataclass_fields__[name].default  # type: ignore[attr-defined]
        if not isinstance(value, str):
            raise ConfigError(f"{name} must be a string, got {value!r}")
        return value

    @staticmethod
    def _validate_number(value: object, name: str, minimum: float) -> float:
        if value is None:
            return float(Config.__dataclass_fields__[name].default)  # type: ignore[attr-defined]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ConfigError(f"{name} must be a number, got {value!r}")
        if value < minimum:
            raise ConfigError(f"{name} must be >= {minimum}, got {value!r}")
        return float(value)


def default_log_dir() -> Path:
    """Return the platform's per-user directory for the tool's data."""
    if os.name == "nt":
        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            return Path(local_app_data) / "WindowsKeylogger"
        return Path.home() / "AppData" / "Local" / "WindowsKeylogger"
    return Path.home() / ".local" / "share" / "windows-keylogger"
