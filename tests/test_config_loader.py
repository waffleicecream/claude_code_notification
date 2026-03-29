"""Tests for core/config_loader.py"""
import pytest
from pathlib import Path
from unittest.mock import mock_open, patch

from core.config_loader import load_config, validate_config


VALID_YAML = (
    "sounds_dir: C:\\sounds\n"
    "cost_threshold_usd: 1.0\n"
    "python_path: python3\n"
    "sounds:\n"
    "  done: task-complete.wav\n"
    "  permission: ding.wav\n"
    "  error: buzzer.wav\n"
    "  cost: cash-register.wav\n"
)

VALID_CONFIG = {
    "sounds_dir": "C:\\sounds",
    "cost_threshold_usd": 1.0,
    "python_path": "python3",
    "sounds": {
        "done": "task-complete.wav",
        "permission": "ding.wav",
        "error": "buzzer.wav",
        "cost": "cash-register.wav",
    },
}


def test_load_config_success(tmp_path):
    config_file = tmp_path / "config.yaml"
    config_file.write_text(VALID_YAML)
    config = load_config(config_file)
    assert config["sounds_dir"] == "C:\\sounds"
    assert config["cost_threshold_usd"] == 1.0
    assert config["python_path"] == "python3"
    assert config["sounds"]["done"] == "task-complete.wav"


def test_load_config_file_not_found(tmp_path):
    with pytest.raises(FileNotFoundError, match="config.yaml not found"):
        load_config(tmp_path / "missing.yaml")


def test_load_config_invalid_yaml(tmp_path):
    bad_file = tmp_path / "config.yaml"
    bad_file.write_text("key: [unclosed\n")
    with pytest.raises(ValueError, match="Failed to parse"):
        load_config(bad_file)


def test_load_config_not_a_mapping(tmp_path):
    bad_file = tmp_path / "config.yaml"
    bad_file.write_text("- just a list\n")
    with pytest.raises(ValueError, match="must be a YAML mapping"):
        load_config(bad_file)


def test_validate_config_missing_fields():
    with pytest.raises(ValueError, match="missing required fields"):
        validate_config({"sounds_dir": "C:\\sounds"})


def test_validate_config_all_present():
    validate_config(VALID_CONFIG)


def test_validate_config_missing_sound_keys():
    config = {**VALID_CONFIG, "sounds": {"done": "x.wav"}}
    with pytest.raises(ValueError, match="missing keys"):
        validate_config(config)


def test_validate_config_sounds_not_a_mapping():
    config = {**VALID_CONFIG, "sounds": "not-a-dict"}
    with pytest.raises(ValueError, match="must be a mapping"):
        validate_config(config)


def test_validate_config_mute_all_wrong_type():
    config = {**VALID_CONFIG, "mute_all": "yes"}
    with pytest.raises(ValueError, match="'mute_all' must be a boolean"):
        validate_config(config)


def test_validate_config_muted_wrong_type():
    config = {**VALID_CONFIG, "muted": "cost"}
    with pytest.raises(ValueError, match="'muted' must be a list"):
        validate_config(config)
