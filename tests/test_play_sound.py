"""Tests for core/play_sound.py"""
import subprocess
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Patch config loading before importing play_sound
FAKE_CONFIG = {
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


def _make_run_result(returncode=0, stderr=b""):
    result = MagicMock()
    result.returncode = returncode
    result.stderr = stderr
    return result


@patch("core.play_sound.load_config", return_value=FAKE_CONFIG)
@patch("core.play_sound.Path.exists", return_value=True)
@patch("core.play_sound.subprocess.run")
def test_play_sound_calls_powershell(mock_run, mock_exists, mock_cfg):
    mock_run.return_value = _make_run_result()
    from core.play_sound import play_sound
    play_sound("done")
    mock_run.assert_called_once()
    args = mock_run.call_args[0][0]
    assert "powershell.exe" in args[0]
    assert "task-complete.wav" in args[-1]


@patch("core.play_sound.load_config", return_value=FAKE_CONFIG)
@patch("core.play_sound.Path.exists", return_value=True)
@patch("core.play_sound.subprocess.run", side_effect=subprocess.TimeoutExpired(cmd="ps", timeout=15))
def test_play_sound_timeout_does_not_raise(mock_run, mock_exists, mock_cfg):
    from core.play_sound import play_sound
    play_sound("done")  # should not raise


@patch("core.play_sound.load_config", return_value=FAKE_CONFIG)
@patch("core.play_sound.Path.exists", return_value=True)
@patch("core.play_sound.subprocess.run", side_effect=FileNotFoundError("powershell.exe"))
def test_play_sound_missing_powershell_does_not_raise(mock_run, mock_exists, mock_cfg):
    from core.play_sound import play_sound
    play_sound("done")  # should not raise


@patch("core.play_sound.load_config", return_value=FAKE_CONFIG)
@patch("core.play_sound.Path.exists", return_value=False)
@patch("core.play_sound.subprocess.run")
def test_play_sound_skips_missing_file(mock_run, mock_exists, mock_cfg):
    from core.play_sound import play_sound
    play_sound("done")
    mock_run.assert_not_called()


@patch("core.play_sound.load_config", side_effect=FileNotFoundError("no config"))
@patch("core.play_sound.subprocess.run")
def test_play_sound_exits_zero_on_config_error(mock_run, mock_cfg):
    from core.play_sound import play_sound
    with pytest.raises(SystemExit) as exc_info:
        play_sound("done")
    assert exc_info.value.code == 0
    mock_run.assert_not_called()


@patch("core.play_sound.load_config", return_value=FAKE_CONFIG)
@patch("core.play_sound.Path.exists", return_value=True)
@patch("core.play_sound.subprocess.run")
def test_play_sound_logs_powershell_failure(mock_run, mock_exists, mock_cfg):
    mock_run.return_value = _make_run_result(returncode=1, stderr=b"error msg")
    from core.play_sound import play_sound
    play_sound("done")  # should not raise


@patch("core.play_sound.load_config", return_value={**FAKE_CONFIG, "mute_all": True})
@patch("core.play_sound.subprocess.run")
def test_mute_all_suppresses_playback(mock_run, mock_cfg):
    from core.play_sound import play_sound
    play_sound("done")
    mock_run.assert_not_called()


@patch("core.play_sound.load_config", return_value={**FAKE_CONFIG, "muted": ["done"]})
@patch("core.play_sound.subprocess.run")
def test_muted_list_suppresses_matching_key(mock_run, mock_cfg):
    from core.play_sound import play_sound
    play_sound("done")
    mock_run.assert_not_called()


@patch("core.play_sound.load_config", return_value={**FAKE_CONFIG, "muted": ["cost"]})
@patch("core.play_sound.Path.exists", return_value=True)
@patch("core.play_sound.subprocess.run")
def test_muted_list_allows_other_keys(mock_run, mock_exists, mock_cfg):
    mock_run.return_value = _make_run_result()
    from core.play_sound import play_sound
    play_sound("done")
    mock_run.assert_called_once()
