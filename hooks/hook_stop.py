#!/usr/bin/env python3
"""Hook: Stop — fires when Claude Code finishes a task."""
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


def main() -> None:
    payload = read_stdin_payload()
    session_id = payload.get("session_id", "unknown")
    logger.info("Stop hook triggered for session: %s", session_id)

    from core.play_sound import play_sound
    play_sound("done")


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
