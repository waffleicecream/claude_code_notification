"""Tests for core/cost_tracker.py"""
import json
from pathlib import Path
from unittest.mock import MagicMock, mock_open, patch

import pytest

from core.cost_tracker import (
    accumulate_cost,
    calculate_cost,
    has_alerted,
    load_state,
    mark_alerted,
    save_state,
)


def test_calculate_cost_known_model():
    cost = calculate_cost(1_000_000, 0, "claude-sonnet-4-6")
    assert abs(cost - 3.00) < 1e-6


def test_calculate_cost_output_tokens():
    cost = calculate_cost(0, 1_000_000, "claude-sonnet-4-6")
    assert abs(cost - 15.00) < 1e-6


def test_calculate_cost_unknown_model_uses_default():
    cost = calculate_cost(1_000_000, 0, "unknown-model")
    default_cost = calculate_cost(1_000_000, 0, "default")
    assert abs(cost - default_cost) < 1e-9


def test_load_state_missing_file(tmp_path):
    with patch("core.cost_tracker.STATE_DIR", tmp_path):
        state = load_state("nonexistent-session")
    assert state == {}


def test_load_state_corrupt_json(tmp_path):
    (tmp_path / "bad-session.json").write_text("{{not json}}")
    with patch("core.cost_tracker.STATE_DIR", tmp_path):
        state = load_state("bad-session")
    assert state == {}


def test_save_and_load_state(tmp_path):
    with patch("core.cost_tracker.STATE_DIR", tmp_path):
        save_state("sess1", {"total_usd": 0.5, "alerted": False})
        state = load_state("sess1")
    assert state["total_usd"] == 0.5
    assert state["alerted"] is False


def test_has_alerted_false_when_no_state(tmp_path):
    with patch("core.cost_tracker.STATE_DIR", tmp_path):
        assert has_alerted("new-session") is False


def test_mark_alerted_sets_flag(tmp_path):
    with patch("core.cost_tracker.STATE_DIR", tmp_path):
        assert has_alerted("sess2") is False
        mark_alerted("sess2")
        assert has_alerted("sess2") is True


def test_accumulate_cost_increases_total(tmp_path):
    with patch("core.cost_tracker.STATE_DIR", tmp_path):
        total1 = accumulate_cost("sess3", 100_000, 50_000, "claude-sonnet-4-6")
        total2 = accumulate_cost("sess3", 100_000, 50_000, "claude-sonnet-4-6")
    assert total2 > total1


def test_accumulate_cost_persists_across_calls(tmp_path):
    with patch("core.cost_tracker.STATE_DIR", tmp_path):
        accumulate_cost("sess4", 0, 0, "claude-sonnet-4-6")
        accumulate_cost("sess4", 1_000_000, 0, "claude-sonnet-4-6")
        state = load_state("sess4")
    assert abs(state["total_usd"] - 3.00) < 1e-6
