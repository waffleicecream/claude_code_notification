"""Event registry — single source of truth for all Claude Code hook events.

To add a new event:
  1. Add an entry here with its config key, label, description, hook script, and Claude event name.
  2. Create hooks/hook_<key>.py for the new event.
  3. Re-run setup.py to wire the new hook into ~/.claude/settings.json.

All other modules (config_loader, setup, ui) derive their event lists from this dict.
"""

EVENTS: dict[str, dict] = {
    "done": {
        "label": "Stop",
        "description": "Claude finishes a task",
        "hook_script": "hook_stop.py",
        "claude_event": "Stop",
    },
    "permission": {
        "label": "PermissionRequest",
        "description": "Claude needs your approval",
        "hook_script": "hook_permission.py",
        "claude_event": "PermissionRequest",
    },
    "error": {
        "label": "PostToolUseFailure",
        "description": "A tool call fails",
        "hook_script": "hook_error.py",
        "claude_event": "PostToolUseFailure",
    },
    "cost": {
        "label": "PostToolUse",
        "description": "Session spend threshold crossed",
        "hook_script": "hook_cost.py",
        "claude_event": "PostToolUse",
    },
}
