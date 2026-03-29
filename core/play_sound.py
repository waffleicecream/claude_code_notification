import logging
import subprocess
import sys
from pathlib import Path

from core.config_loader import load_config

logger = logging.getLogger(__name__)

_CONFIG_PATH = Path(__file__).parent.parent / "config.yaml"


def play_sound(event_key: str) -> None:
    """Play the configured sound for an event key using PowerShell's Media.SoundPlayer."""
    try:
        config = load_config(_CONFIG_PATH)
    except (FileNotFoundError, ValueError) as exc:
        logger.error("Cannot load config: %s", exc)
        sys.exit(0)

    try:
        filename = config["sounds"][event_key]
    except KeyError:
        logger.error("No sound configured for event key: %s", event_key)
        sys.exit(0)

    if config.get("mute_all"):
        logger.info("Muted (mute_all=true): %s", event_key)
        return

    if event_key in config.get("muted", []):
        logger.info("Muted: %s", event_key)
        return

    try:
        wav_path = _resolve_sound_path(config["sounds_dir"], filename)
    except ValueError as exc:
        logger.error("Invalid sound path: %s", exc)
        sys.exit(0)

    if not Path(wav_path).exists():
        logger.warning("Sound file not found, skipping playback: %s", wav_path)
        return

    _invoke_powershell(wav_path, event_key)


def _resolve_sound_path(sounds_dir: str, filename: str) -> str:
    """Resolve the full path to a sound file, handling relative sounds_dir.

    Raises ValueError if the resolved path escapes sounds_dir.
    """
    sounds_path = Path(sounds_dir)
    if not sounds_path.is_absolute():
        sounds_path = _CONFIG_PATH.parent / sounds_path
    sounds_root = sounds_path.resolve()
    resolved = (sounds_root / filename).resolve()
    if not resolved.is_relative_to(sounds_root):
        raise ValueError(f"Sound filename escapes sounds_dir: {filename!r}")
    return str(resolved)


def play_wav(wav_path: str) -> dict:
    """Play a wav file by absolute path. Returns {"ok": bool, "error": str|None}.

    Used by the web UI to test sounds without going through the full config/event pipeline.
    """
    if not Path(wav_path).exists():
        return {"ok": False, "error": f"File not found: {wav_path}"}
    return _invoke_powershell(wav_path, wav_path)


def _invoke_powershell(wav_path: str, sound_name: str) -> dict:
    """Invoke powershell.exe to play the given .wav file synchronously.

    Returns {"ok": bool, "error": str|None}.
    """
    safe_path = wav_path.replace("'", "''")  # PowerShell single-quote escape
    command = f"(New-Object Media.SoundPlayer '{safe_path}').PlaySync()"
    try:
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command", command],
            capture_output=True,
            timeout=15,
        )
    except subprocess.TimeoutExpired:
        logger.error("PowerShell timed out playing sound: %s", sound_name)
        return {"ok": False, "error": "PowerShell timed out"}
    except FileNotFoundError:
        logger.error("powershell.exe not found — cannot play sound: %s", sound_name)
        return {"ok": False, "error": "powershell.exe not found"}

    if result.returncode != 0:
        stderr = result.stderr.decode("utf-8", errors="replace").strip()
        logger.warning(
            "PowerShell exited %d playing %s: %s",
            result.returncode,
            sound_name,
            stderr,
        )
        return {"ok": False, "error": stderr or f"PowerShell exited {result.returncode}"}

    logger.info("Played sound: %s", sound_name)
    return {"ok": True, "error": None}
