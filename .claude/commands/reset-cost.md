Clear the cost tracking state file for a session so the $1 threshold can be re-tested.

Usage: /reset-cost <session_id>

Steps:
1. Construct the state file path: `~/.claude/claude-sound-hooks/state/$ARGUMENTS.json`
2. Check if the file exists — if not, print "No state file found for session: $ARGUMENTS" and stop
3. If it exists, delete it and print "Reset cost state for session: $ARGUMENTS"

If no argument is provided, list all files currently in `~/.claude/claude-sound-hooks/state/`
so the user can identify which session ID to reset.
