import logging
from pathlib import Path

import yaml

from core.events import EVENTS

logger = logging.getLogger(__name__)

REQUIRED_FIELDS = ("sounds_dir", "cost_threshold_usd", "python_path", "sounds")
REQUIRED_SOUND_KEYS = tuple(EVENTS.keys())


def load_config(config_path: Path) -> dict:
    """Load and validate config.yaml, returning the config dict."""
    if not config_path.exists():
        raise FileNotFoundError(f"config.yaml not found at {config_path}")

    try:
        with config_path.open("r", encoding="utf-8") as f:
            config = yaml.safe_load(f)
    except yaml.YAMLError as exc:
        raise ValueError(f"Failed to parse config.yaml: {exc}") from exc

    if not isinstance(config, dict):
        raise ValueError("config.yaml must be a YAML mapping")

    validate_config(config)
    return config


def validate_config(config: dict) -> None:
    """Raise ValueError if any required fields or sound keys are missing or unsafe."""
    missing = [field for field in REQUIRED_FIELDS if field not in config]
    if missing:
        raise ValueError(f"config.yaml is missing required fields: {missing}")

    sounds = config["sounds"]
    if not isinstance(sounds, dict):
        raise ValueError("config.yaml 'sounds' must be a mapping")

    missing_sounds = [k for k in REQUIRED_SOUND_KEYS if k not in sounds]
    if missing_sounds:
        raise ValueError(f"config.yaml 'sounds' is missing keys: {missing_sounds}")

    if "mute_all" in config and not isinstance(config["mute_all"], bool):
        raise ValueError("config.yaml 'mute_all' must be a boolean")

    if "muted" in config and not isinstance(config["muted"], list):
        raise ValueError("config.yaml 'muted' must be a list")

    sounds_dir = config["sounds_dir"]
    if ".." in Path(sounds_dir).parts:
        raise ValueError("config.yaml 'sounds_dir' must not contain '..'")

    valid_extensions = {".wav", ".mp3"}
    for key, filename in sounds.items():
        if not isinstance(filename, str):
            raise ValueError(f"config.yaml sounds.{key} must be a string")
        p = Path(filename)
        if p.name != filename:
            raise ValueError(f"config.yaml sounds.{key} must be a plain filename, not a path")
        if p.suffix.lower() not in valid_extensions:
            raise ValueError(f"config.yaml sounds.{key} must end in .wav or .mp3")

    threshold = config["cost_threshold_usd"]
    if not isinstance(threshold, (int, float)) or threshold <= 0:
        raise ValueError("config.yaml 'cost_threshold_usd' must be a positive number")


def write_config(config_path: Path, config: dict) -> None:
    """Write config dict to YAML file. Note: comments are not preserved on save."""
    try:
        with config_path.open("w", encoding="utf-8") as f:
            yaml.dump(config, f, default_flow_style=False, allow_unicode=True, sort_keys=False)
    except OSError as exc:
        raise OSError(f"Cannot write config to {config_path}: {exc}") from exc
