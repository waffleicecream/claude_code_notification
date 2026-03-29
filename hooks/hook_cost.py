#!/usr/bin/env python3
"""Hook: PostToolUse — tracks accumulated session spend and plays cost.wav when threshold crossed."""
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

_CONFIG_PATH = Path(__file__).parent.parent / "config.yaml"


def main() -> None:
    payload = read_stdin_payload()
    session_id = payload.get("session_id", "unknown")
    usage = payload.get("usage", {})
    input_tokens = int(usage.get("input_tokens", 0))
    output_tokens = int(usage.get("output_tokens", 0))
    model = payload.get("model", "default")

    logger.info(
        "PostToolUse hook: session=%s input_tokens=%d output_tokens=%d model=%s",
        session_id,
        input_tokens,
        output_tokens,
        model,
    )

    threshold = load_threshold()
    check_and_alert(session_id, input_tokens, output_tokens, model, threshold)


def load_threshold() -> float:
    """Load cost_threshold_usd from config.yaml; return 1.0 on failure."""
    from core.config_loader import load_config
    try:
        config = load_config(_CONFIG_PATH)
        return float(config.get("cost_threshold_usd", 1.0))
    except (FileNotFoundError, ValueError) as exc:
        logger.warning("Could not load config, using default threshold $1.00: %s", exc)
        return 1.0


def check_and_alert(
    session_id: str,
    input_tokens: int,
    output_tokens: int,
    model: str,
    threshold: float,
) -> None:
    """Accumulate spend and play cost.wav once when threshold is crossed."""
    from core.cost_tracker import accumulate_cost, has_alerted, mark_alerted
    from core.play_sound import play_sound

    if has_alerted(session_id):
        logger.info("Session %s already alerted — skipping", session_id)
        return

    total = accumulate_cost(session_id, input_tokens, output_tokens, model)

    if total >= threshold:
        logger.info(
            "Session %s crossed threshold $%.2f (total $%.4f) — playing cost sound",
            session_id,
            threshold,
            total,
        )
        play_sound("cost")
        mark_alerted(session_id)


def read_stdin_payload() -> dict:
    """Read and parse JSON from stdin; exit 0 on failure."""
    try:
        raw = sys.stdin.read()
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        logger.error("Invalid JSON on stdin: %s", exc)
        sys.exit(0)


if __name__ == "__main__":
    main()
