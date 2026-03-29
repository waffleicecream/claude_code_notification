# Claude Code Audio Notifier

Four events, four sounds. Hooks into Claude Code's lifecycle and plays `.wav` files.

| Hook Event          | Trigger                               | Config key    |
|---------------------|---------------------------------------|---------------|
| `Stop`              | Claude Code finishes a task           | `done`        |
| `PermissionRequest` | Claude Code needs user permission     | `permission`  |
| `PostToolUseFailure`| Any tool call fails                   | `error`       |
| `PostToolUse`       | Session spend crosses $1 (accumulated)| `cost`        |

---

## Key Constraints

- **Windows and WSL only.** Do not add cross-platform branches.
- **Audio method is always PowerShell.** `powershell.exe -NoProfile -Command "(New-Object Media.SoundPlayer 'PATH').PlaySync()"`. Never use subprocess with Linux audio tools.
- **Sound files live in `sounds/` inside the project.** Folder tracked via `.gitkeep`; actual audio files are gitignored.
- **Filenames are never hardcoded.** `config.yaml` maps event keys to filenames. `core/play_sound.py` resolves the full path at runtime.
- **`config.yaml` is always gitignored.** Ship `config.yaml.example` instead.
- **`setup.py` is the only file that writes outside the repo.** Touches `~/.claude/settings.json` and creates `~/.claude/claude-sound-hooks/state/`. Always backs up `settings.json` before modifying.
- **No transcript content is read or logged.** The cost hook reads token usage metadata only — never transcript file contents.

---

## How Hooks Work

Each hook: reads JSON from stdin → plays sound via `core/play_sound.py` → exits 0. Hooks never block Claude Code.

`hook_cost.py` additionally accumulates spend via `core/cost_tracker.py` and plays the cost sound once when the threshold is crossed. An `alerted` flag in the state file prevents repeat alerts. State lives in `~/.claude/claude-sound-hooks/state/<session_id>.json`.

`core/events.py` is the single source of truth for the event→hook mapping. `setup.py` reads from it to build the hooks block in `~/.claude/settings.json`.

---

## Code Standards

### Error Handling
```python
try:
    result = subprocess.run([...], capture_output=True, timeout=10)
except subprocess.TimeoutExpired:
    logger.error("PowerShell timed out playing sound: %s", sound_name)
    sys.exit(0)  # hooks must never crash Claude Code — always exit 0 on failure
```
Never use bare `except:`. Always log with context. Hooks exit `0` even on failure.

### Type Hints
All functions require type hints on parameters and return values.

### Logging
```python
logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
```
`INFO` for successful events, `WARNING` for recoverable issues, `ERROR` for failures. Never `print()`.

### Functions
One responsibility per function. Max ~30 lines. Name as verbs: `play_`, `load_`, `accumulate_`, `patch_`.

---

## Testing Standards

- Mock all subprocess calls — never invoke real PowerShell in tests
- Mock all file I/O for cost tracker tests
- Test the sad path: missing config, malformed JSON stdin, PowerShell timeout

---

## Security

- `config.yaml` and `sounds/*.wav`/`*.mp3` are gitignored — never commit personal config or audio files
- Hook scripts validate stdin JSON before processing
- `setup.py` backs up `~/.claude/settings.json` before any modification
- No API keys, tokens, credentials, or personal paths in this project
