import json
import logging
import re
from pathlib import Path

logger = logging.getLogger(__name__)

STATE_DIR = Path.home() / ".claude" / "claude-sound-hooks" / "state"

# Pricing constants (USD per 1M tokens) — update when Anthropic changes pricing
MODEL_PRICING: dict[str, dict[str, float]] = {
    "claude-opus-4-6": {"input": 15.00, "output": 75.00},
    "claude-sonnet-4-6": {"input": 3.00, "output": 15.00},
    "claude-haiku-4-5": {"input": 0.80, "output": 4.00},
    # Fallback for unknown models
    "default": {"input": 3.00, "output": 15.00},
}


def accumulate_cost(session_id: str, input_tokens: int, output_tokens: int, model: str) -> float:
    """Add token costs to the session state and return the new total spend."""
    state = load_state(session_id)
    cost = calculate_cost(input_tokens, output_tokens, model)
    state["total_usd"] = state.get("total_usd", 0.0) + cost
    save_state(session_id, state)
    logger.info(
        "Session %s: +$%.6f → $%.6f total",
        session_id,
        cost,
        state["total_usd"],
    )
    return state["total_usd"]


def calculate_cost(input_tokens: int, output_tokens: int, model: str) -> float:
    """Return the USD cost for the given token counts and model."""
    pricing = MODEL_PRICING.get(model, MODEL_PRICING["default"])
    return (input_tokens * pricing["input"] + output_tokens * pricing["output"]) / 1_000_000


def has_alerted(session_id: str) -> bool:
    """Return True if the cost alert has already fired for this session."""
    state = load_state(session_id)
    return bool(state.get("alerted", False))


def mark_alerted(session_id: str) -> None:
    """Set the alerted flag so the cost sound fires only once per session."""
    state = load_state(session_id)
    state["alerted"] = True
    save_state(session_id, state)
    logger.info("Session %s: cost alert marked as fired", session_id)


def load_state(session_id: str) -> dict:
    """Load the JSON state file for the session, returning {} if missing or corrupt."""
    path = _state_path(session_id)
    if not path.exists():
        return {}
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError) as exc:
        logger.warning("Could not read state file %s: %s", path, exc)
        return {}


def save_state(session_id: str, state: dict) -> None:
    """Persist the session state dict to disk, creating the directory if needed."""
    path = _state_path(session_id)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as f:
            json.dump(state, f)
        path.chmod(0o600)
    except OSError as exc:
        logger.error("Could not write state file %s: %s", path, exc)


def _sanitize_session_id(session_id: str) -> str:
    """Strip characters that could enable path traversal from a session ID."""
    sanitized = re.sub(r"[^a-zA-Z0-9_-]", "_", session_id)
    return sanitized or "unknown"


def _state_path(session_id: str) -> Path:
    """Return the Path for the session's state file."""
    return STATE_DIR / f"{_sanitize_session_id(session_id)}.json"
