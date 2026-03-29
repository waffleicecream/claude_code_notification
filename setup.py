#!/usr/bin/env python3
"""
setup.py — Install claude-sound-hooks into ~/.claude/settings.json.

Steps:
1. Verify powershell.exe is reachable
2. Validate config.yaml exists and has required fields
3. Back up ~/.claude/settings.json → ~/.claude/settings.json.backup
4. Patch hook commands into ~/.claude/settings.json
5. Create ~/.claude/claude-sound-hooks/state/ directory
6. Print success/failure summary
"""
import json
import logging
import shutil
import subprocess
import sys
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).parent.resolve()
SETTINGS_PATH = Path.home() / ".claude" / "settings.json"
SETTINGS_BACKUP = Path.home() / ".claude" / "settings.json.backup"
STATE_DIR = Path.home() / ".claude" / "claude-sound-hooks" / "state"
CONFIG_PATH = REPO_ROOT / "config.yaml"


def main() -> None:
    steps = [
        ("Verify powershell.exe is reachable", verify_powershell),
        ("Validate config.yaml", validate_config),
        ("Verify sound files exist", verify_sound_files),
        ("Back up settings.json", backup_settings),
        ("Patch hook commands into settings.json", patch_settings),
        ("Create state directory", create_state_dir),
    ]

    failures: list[str] = []
    for label, fn in steps:
        try:
            fn()
            print(f"  OK  {label}")
        except Exception as exc:
            print(f"FAIL  {label}: {exc}")
            failures.append(label)

    print()
    if failures:
        print(f"Setup failed — {len(failures)} issue(s). Fix the above errors and re-run.")
        sys.exit(1)
    else:
        print("Setup complete. Hooks are active.")


def verify_powershell() -> None:
    """Confirm powershell.exe can be executed."""
    try:
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command", "echo ok"],
            capture_output=True,
            timeout=10,
        )
    except FileNotFoundError as exc:
        raise RuntimeError("powershell.exe not found in PATH") from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("powershell.exe timed out") from exc

    if result.returncode != 0:
        stderr = result.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"powershell.exe exited {result.returncode}: {stderr}")


def validate_config() -> None:
    """Ensure config.yaml exists and is valid."""
    sys.path.insert(0, str(REPO_ROOT))
    from core.config_loader import load_config
    load_config(CONFIG_PATH)


def verify_sound_files() -> None:
    """Ensure each configured sound file exists in sounds_dir."""
    sys.path.insert(0, str(REPO_ROOT))
    from core.config_loader import load_config
    config = load_config(CONFIG_PATH)
    sounds_dir = Path(config["sounds_dir"])
    if not sounds_dir.is_absolute():
        sounds_dir = REPO_ROOT / sounds_dir
    missing = [
        f"{key}: {sounds_dir / filename}"
        for key, filename in config["sounds"].items()
        if not (sounds_dir / filename).exists()
    ]
    if missing:
        raise RuntimeError("Missing sound files:\n  " + "\n  ".join(missing))


def backup_settings() -> None:
    """Copy settings.json to settings.json.backup, creating an empty one if absent."""
    if SETTINGS_PATH.exists():
        shutil.copy2(SETTINGS_PATH, SETTINGS_BACKUP)
        logger.info("Backed up settings.json to %s", SETTINGS_BACKUP)
    else:
        SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
        SETTINGS_PATH.write_text("{}", encoding="utf-8")
        logger.info("Created empty settings.json at %s", SETTINGS_PATH)


def patch_settings() -> None:
    """Add or replace the hooks block in ~/.claude/settings.json."""
    sys.path.insert(0, str(REPO_ROOT))
    from core.config_loader import load_config
    config = load_config(CONFIG_PATH)
    python = config.get("python_path", "python3")

    hooks = build_hooks_block(python)

    try:
        raw = SETTINGS_PATH.read_text(encoding="utf-8")
        settings = json.loads(raw) if raw.strip() else {}
    except (json.JSONDecodeError, OSError) as exc:
        raise RuntimeError(f"Cannot read settings.json: {exc}") from exc

    settings["hooks"] = hooks

    try:
        SETTINGS_PATH.write_text(json.dumps(settings, indent=2), encoding="utf-8")
    except OSError as exc:
        raise RuntimeError(f"Cannot write settings.json: {exc}") from exc

    logger.info("Patched hooks into %s", SETTINGS_PATH)


def build_hooks_block(python: str) -> dict:
    """Return the hooks dict to be written into settings.json, derived from the event registry."""
    sys.path.insert(0, str(REPO_ROOT))
    from core.events import EVENTS

    def hook_entry(script_name: str) -> list[dict]:
        script_path = (REPO_ROOT / "hooks" / script_name).as_posix()
        return [{"hooks": [{"type": "command", "command": f"{python} {script_path}"}]}]

    return {
        event["claude_event"]: hook_entry(event["hook_script"])
        for event in EVENTS.values()
    }


def create_state_dir() -> None:
    """Create the runtime state directory outside the repo."""
    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise RuntimeError(f"Cannot create state dir {STATE_DIR}: {exc}") from exc
    logger.info("State directory: %s", STATE_DIR)


if __name__ == "__main__":
    main()
