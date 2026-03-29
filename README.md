# Claude Code Audio Notifier

Plays distinct `.wav` sounds when Claude Code lifecycle events fire — so you know what's happening without watching the terminal.

| Event | Trigger | Config key |
|---|---|---|
| `Stop` | Claude finishes a task | `done` |
| `PermissionRequest` | Claude needs your approval | `permission` |
| `PostToolUseFailure` | Any tool call fails | `error` |
| `PostToolUse` | Session spend crosses threshold | `cost` |

Works on **Windows** and **WSL**. Audio plays via PowerShell — no Linux audio stack needed.

---

## Setup (under 5 minutes)

### 1. Get .wav files

Drop four `.wav` files into the `sounds/` folder inside this project. Name them whatever you like — you'll map the names in `config.yaml`.

Free sources: [freesound.org](https://freesound.org), Windows built-in sounds at `C:\Windows\Media\`.

### 2. Configure

```bash
cp config.yaml.example config.yaml
```

Edit `config.yaml` and set your filenames:

```yaml
sounds_dir: "./sounds"
cost_threshold_usd: 1.00
python_path: "python3"
sounds:
  done: "your-done-sound.wav"
  permission: "your-permission-sound.wav"
  error: "your-error-sound.wav"
  cost: "your-cost-sound.wav"
```

### 3. Install dependencies

```bash
pip install pyyaml flask
```

### 4. Run setup

```bash
python setup.py
```

This backs up `~/.claude/settings.json`, patches in the hook commands, and creates the state directory.

### 5. Verify audio

```bash
python test_audio.py
```

### 6. Verify hooks are wired

```
/check-setup
```

---

## Slash Commands

| Command | Purpose |
|---|---|
| `/test-hooks` | Fire all 4 hooks with fake payloads — verify wiring |
| `/check-setup` | Audit installation without modifying anything |
| `/reset-cost <session_id>` | Clear cost state so the threshold can be re-tested |

---

## Running Tests

```bash
python -m pytest tests/
```

All tests mock subprocess and file I/O — no actual sounds play during tests.

---

## How Cost Tracking Works

`hook_cost.py` fires on every `PostToolUse` event. It:

1. Reads `input_tokens` and `output_tokens` from the hook payload
2. Calculates spend using model pricing constants in `core/cost_tracker.py`
3. Accumulates the total in `~/.claude/claude-sound-hooks/state/<session_id>.json`
4. Plays `cost.wav` **once** when the total crosses `cost_threshold_usd`

The alert fires at most once per session. Use `/reset-cost <session_id>` to re-test.

---

## Web UI

Instead of editing `config.yaml` by hand, run the settings UI:

```bash
python ui.py
```

Opens `http://localhost:5000` in your browser. From there you can:
- Change which sound file plays for each event
- Mute individual events or everything at once
- Test each sound before saving
- Update the sounds folder and cost threshold

Changes are written back to `config.yaml` on save.

---

## Project Structure

```
claude-sound-hooks/
├── config.yaml.example   # copy to config.yaml and fill in your paths
├── setup.py              # installs hooks into ~/.claude/settings.json
├── ui.py                 # web UI (python ui.py → localhost:5000)
├── test_audio.py         # manual audio verification
├── hooks/                # hook entry points (one per event)
├── core/
│   ├── events.py         # event registry — add new events here
│   ├── play_sound.py     # PowerShell audio bridge
│   ├── config_loader.py  # config read/write
│   └── cost_tracker.py   # session spend tracking
├── sounds/               # drop your .wav files here (gitignored)
├── templates/            # Flask HTML templates
├── tests/                # unit tests
└── .claude/commands/     # slash commands (test-hooks, check-setup, reset-cost)
```

---

## Security Notes

- `config.yaml` is gitignored — personal paths never enter version control
- Session state lives in `~/.claude/claude-sound-hooks/state/` — outside the repo
- Hook scripts validate stdin JSON before processing
- `setup.py` always backs up `settings.json` before touching it
- No API keys or credentials anywhere in this project
