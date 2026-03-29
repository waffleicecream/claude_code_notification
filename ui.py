"""ui.py — Web UI for Claude Notifier settings.

Usage:
    python ui.py
    Opens a browser at http://localhost:5000 to configure sounds and muting.
"""
import logging
import os
import signal
import sys
import threading
import time
import webbrowser
from pathlib import Path

from flask import Flask, jsonify, redirect, render_template, request, url_for

sys.path.insert(0, str(Path(__file__).parent))

from core.config_loader import load_config, write_config
from core.events import EVENTS
from core.play_sound import play_wav

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

CONFIG_PATH = Path(__file__).parent / "config.yaml"
REPO_ROOT = Path(__file__).parent

app = Flask(__name__)


def list_sound_files(sounds_dir: str) -> list[str]:
    """Return sorted list of .wav and .mp3 filenames found in sounds_dir."""
    resolved = resolve_sounds_dir(sounds_dir)
    if not resolved.is_dir():
        return []
    return sorted(
        p.name for p in resolved.iterdir()
        if p.suffix.lower() in (".wav", ".mp3")
    )


def resolve_sounds_dir(sounds_dir: str) -> Path:
    """Resolve sounds_dir to an absolute Path (relative paths are from project root)."""
    path = Path(sounds_dir)
    if not path.is_absolute():
        path = REPO_ROOT / path
    return path


@app.route("/")
def index() -> str:
    error = request.args.get("error")
    config = None
    sound_files: list[str] = []

    try:
        config = load_config(CONFIG_PATH)
        sound_files = list_sound_files(config.get("sounds_dir", "./sounds"))
    except (FileNotFoundError, ValueError) as exc:
        error = str(exc)

    return render_template(
        "index.html",
        config=config,
        events=EVENTS,
        sound_files=sound_files,
        error=error,
        saved=request.args.get("saved"),
    )


@app.route("/save", methods=["POST"])
def save():
    try:
        config = load_config(CONFIG_PATH)
    except (FileNotFoundError, ValueError) as exc:
        return redirect(url_for("index", error=str(exc)))

    config["sounds_dir"] = request.form.get("sounds_dir", config["sounds_dir"])

    try:
        config["cost_threshold_usd"] = float(
            request.form.get("cost_threshold_usd", config["cost_threshold_usd"])
        )
    except ValueError:
        return redirect(url_for("index", error="Cost threshold must be a number"))

    config["mute_all"] = "mute_all" in request.form
    config["muted"] = [key for key in EVENTS if f"muted_{key}" in request.form]
    config["sounds"] = {
        key: request.form.get(f"sound_{key}", config["sounds"].get(key, ""))
        for key in EVENTS
    }

    try:
        write_config(CONFIG_PATH, config)
    except OSError as exc:
        return redirect(url_for("index", error=str(exc)))

    logger.info("Config saved")
    return redirect(url_for("index", saved=1))


@app.route("/api/sounds")
def api_sounds():
    """Return JSON list of sound files in sounds_dir (query param)."""
    sounds_dir = request.args.get("sounds_dir", "./sounds")
    return jsonify(list_sound_files(sounds_dir))


@app.route("/api/test", methods=["POST"])
def api_test():
    """Play a sound file immediately. Body: {"file": "name.wav", "sounds_dir": "./sounds"}."""
    data = request.get_json(silent=True) or {}
    filename = data.get("file", "")
    sounds_dir = data.get("sounds_dir", "./sounds")

    if not filename:
        return jsonify({"ok": False, "error": "No filename provided"})

    if Path(filename).name != filename or Path(filename).suffix.lower() not in (".wav", ".mp3"):
        return jsonify({"ok": False, "error": "Invalid filename"})

    sounds_root = resolve_sounds_dir(sounds_dir).resolve()
    wav_path = (sounds_root / filename).resolve()
    if not wav_path.is_relative_to(sounds_root):
        return jsonify({"ok": False, "error": "Invalid file path"})

    return jsonify(play_wav(str(wav_path)))


@app.route("/quit", methods=["POST"])
def quit_server():
    """Shut down the Flask server by sending SIGINT to the process."""
    threading.Thread(
        target=lambda: (time.sleep(0.3), os.kill(os.getpid(), signal.SIGINT))
    ).start()
    return jsonify({"ok": True})


def _open_browser() -> None:
    time.sleep(0.8)
    webbrowser.open("http://localhost:5000")


if __name__ == "__main__":
    threading.Thread(target=_open_browser, daemon=True).start()
    app.run(host="127.0.0.1", port=5000, debug=False)
