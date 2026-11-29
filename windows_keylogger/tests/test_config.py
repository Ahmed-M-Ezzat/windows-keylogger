"""Tests for configuration loading, validation, and default resolution."""

import json
import os
from pathlib import Path

import pytest

from windows_keylogger.config import Config, ConfigError


def test_defaults_when_no_file_given():
    config = Config.load(None)
    assert config.log_format == "text"
    assert config.log_mouse_movement is False
    assert config.max_bytes == 10_485_760
    assert config.max_backups == 5
    assert config.hotkey == "<ctrl>+<alt>+k"
    assert config.flush_interval == 0.0
    assert config.log_file is None


def test_defaults_when_file_missing(tmp_path):
    config = Config.load(tmp_path / "nope.json")
    assert config.log_format == "text"


def test_file_values_override_defaults(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"log_format": "jsonl", "max_bytes": 1024}))
    config = Config.load(path)
    assert config.log_format == "jsonl"
    assert config.max_bytes == 1024
    assert config.max_backups == 5


def test_unknown_keys_are_ignored(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"not_a_real_option": 1}))
    config = Config.load(path)
    assert config.log_format == "text"


def test_wrong_type_raises_config_error(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"max_bytes": "not-a-number"}))
    with pytest.raises(ConfigError):
        Config.load(path)


def test_invalid_log_format_raises_config_error(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"log_format": "yaml"}))
    with pytest.raises(ConfigError):
        Config.load(path)


def test_negative_max_backups_raises_config_error(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"max_backups": -1}))
    with pytest.raises(ConfigError):
        Config.load(path)


def test_boolean_is_not_accepted_as_an_integer(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"max_bytes": True}))
    with pytest.raises(ConfigError):
        Config.load(path)


def test_malformed_json_raises_config_error(tmp_path):
    path = tmp_path / "config.json"
    path.write_text("{not json")
    with pytest.raises(ConfigError):
        Config.load(path)


def test_config_root_must_be_an_object(tmp_path):
    path = tmp_path / "config.json"
    path.write_text("[1, 2, 3]")
    with pytest.raises(ConfigError):
        Config.load(path)


def test_resolved_log_file_uses_configured_path(tmp_path):
    target = tmp_path / "out.log"
    assert Config(log_file=target).resolved_log_file() == target


def test_resolved_log_file_defaults_to_platform_location():
    resolved = Config().resolved_log_file()
    assert resolved.name == "keylog.log"


def test_an_integer_error_names_the_offending_value(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"max_bytes": "nope"}))
    with pytest.raises(ConfigError) as excinfo:
        Config.load(path)
    message = str(excinfo.value)
    assert "max_bytes" in message
    assert "nope" in message


def test_a_too_small_integer_error_names_the_offending_value(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"max_bytes": 0}))
    with pytest.raises(ConfigError) as excinfo:
        Config.load(path)
    message = str(excinfo.value)
    assert "max_bytes" in message
    assert "0" in message


def test_a_boolean_error_names_the_offending_value(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"log_mouse_movement": "yes"}))
    with pytest.raises(ConfigError) as excinfo:
        Config.load(path)
    assert "log_mouse_movement" in str(excinfo.value)
    assert "yes" in str(excinfo.value)


def test_default_log_dir_is_named_for_the_project(monkeypatch, tmp_path):
    from windows_keylogger.config import default_log_dir

    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(os, "name", "nt")
    assert default_log_dir() == tmp_path / "WindowsKeylogger"


def test_default_log_dir_on_posix_is_named_for_the_project(monkeypatch, tmp_path):
    from windows_keylogger.config import default_log_dir

    monkeypatch.setattr(os, "name", "posix")
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    assert default_log_dir() == tmp_path / ".local" / "share" / "windows-keylogger"
