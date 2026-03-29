Verify the installation is correctly configured without modifying anything.

Check the following and report status for each:

1. `powershell.exe -NoProfile -Command "echo ok"` — confirm PowerShell is reachable from this environment
2. Check that `config.yaml` exists in the project root (not just `config.yaml.example`)
3. Validate `config.yaml` has all required fields: `sounds_dir`, `cost_threshold_usd`, `python_path`, and `sounds` keys `done`, `permission`, `error`, `cost`
4. Verify each configured sound file exists in `sounds_dir`
5. Check that `~/.claude/settings.json` contains hook entries for Stop, PermissionRequest, PostToolUseFailure, and PostToolUse
6. Check that `~/.claude/claude-sound-hooks/state/` directory exists

Print a clear PASS or FAIL for each check with a one-line explanation.
Print a final summary line: "Setup complete" or "X issue(s) found — run setup.py to fix".
