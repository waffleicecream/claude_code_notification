Fire all 4 hook scripts manually using fake stdin payloads to verify wiring.

Run each of the following in sequence and report pass/fail for each:

1. `echo '{"session_id":"test-session","hook_event_name":"Stop"}' | python hooks/hook_stop.py`
2. `echo '{"session_id":"test-session","hook_event_name":"PermissionRequest","tool_name":"Bash"}' | python hooks/hook_permission.py`
3. `echo '{"session_id":"test-session","hook_event_name":"PostToolUseFailure","tool_name":"Bash","tool_response":{"stderr":"test error"}}' | python hooks/hook_error.py`
4. `echo '{"session_id":"test-session","hook_event_name":"PostToolUse","tool_name":"Bash","usage":{"input_tokens":1000,"output_tokens":500}}' | python hooks/hook_cost.py`

For each: show the command, show stdout/stderr output, and report whether it exited 0.
Summarise pass/fail count at the end.
Note: these test the wiring only — actual audio requires .wav files to be in place.
