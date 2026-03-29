#!/usr/bin/env python3
"""
test_audio.py — Manually verify all 4 sounds play correctly.

Usage:
    python test_audio.py

Place .wav files in the sounds_dir configured in config.yaml before running.
"""
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from core.config_loader import load_config
from core.play_sound import _resolve_sound_path

CONFIG_PATH = Path(__file__).parent / "config.yaml"
PAUSE_SECONDS = 2


def main() -> None:
    try:
        config = load_config(CONFIG_PATH)
    except (FileNotFoundError, ValueError) as exc:
        print(f"ERROR: Cannot load config.yaml: {exc}")
        sys.exit(1)

    sounds_dir = config["sounds_dir"]
    sound_entries = list(config["sounds"].items())  # [(key, filename), ...]
    results: list[tuple[str, bool, str]] = []

    for i, (key, filename) in enumerate(sound_entries, start=1):
        wav_path = _resolve_sound_path(sounds_dir, filename)
        label = f"{filename} ({key})"

        print(f"[{i}/{len(sound_entries)}] Playing: {label} ...", end=" ", flush=True)

        if not Path(wav_path).exists():
            msg = f"SKIP — file not found: {wav_path}"
            print(msg)
            results.append((label, False, msg))
            continue

        ok, err = play_and_capture(wav_path, key)
        if ok:
            print("OK")
            results.append((label, True, ""))
        else:
            print(f"FAIL — {err}")
            results.append((label, False, err))

        if i < len(sound_entries):
            time.sleep(PAUSE_SECONDS)

    print()
    failures = [(label, err) for label, ok, err in results if not ok]
    if not failures:
        print("All sounds verified. Audio pipeline is working.")
        sys.exit(0)
    else:
        print(f"{len(failures)}/{len(sound_entries)} sound(s) failed:")
        for label, err in failures:
            print(f"  {label}: {err}")
        sys.exit(1)


def play_and_capture(wav_path: str, sound_name: str) -> tuple[bool, str]:
    """Invoke PowerShell to play the wav; return (success, error_message)."""
    safe_path = wav_path.replace("'", "''")  # PowerShell single-quote escape
    command = f"(New-Object Media.SoundPlayer '{safe_path}').PlaySync()"
    try:
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command", command],
            capture_output=True,
            timeout=15,
        )
    except subprocess.TimeoutExpired:
        return False, "PowerShell timed out"
    except FileNotFoundError:
        return False, "powershell.exe not found"

    if result.returncode != 0:
        stderr = result.stderr.decode("utf-8", errors="replace").strip()
        return False, f"exit {result.returncode}: {stderr}"

    return True, ""


if __name__ == "__main__":
    main()
