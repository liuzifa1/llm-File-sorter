# llm-File-sorter

Lightweight Python + LLM automation for sorting files into folders and renaming them based on filename/content patterns.

> **Project status:** This repository is a legacy personal setup and is not actively maintained.  
> If you are starting fresh, consider newer agent/tooling stacks first (for example **OpenClaw**) and use this repo mainly as a reference.

## What this project does

- Scans files in a source directory
- Sends one file at a time to a local LLM (Ollama by default)
- Calls a tool function to:
  - create destination folders automatically
  - move files
  - rename files with extension preserved
- Logs all actions to daily log files
- Can run on a schedule via `systemd` timer

## Repository structure

- `/home/runner/work/llm-File-sorter/llm-File-sorter/organizer.py` — main script
- `/home/runner/work/llm-File-sorter/llm-File-sorter/fileagent.service` — systemd oneshot service
- `/home/runner/work/llm-File-sorter/llm-File-sorter/fileagent.timer` — systemd schedule

## Requirements

- Linux
- Python 3.9+
- Ollama running locally (default path in script uses local Ollama Python SDK)
- Python package:
  - `ollama`

Example install:

```bash
pip install ollama
```

## Quick start

1. Copy this repo files to your preferred working directory.
2. Edit `/home/runner/work/llm-File-sorter/llm-File-sorter/organizer.py`:
   - `SOURCE_DIR`
   - `TARGET_BASE`
   - `AGENT_PATH`
   - `MODEL_NAME`
3. Run once manually:

```bash
python3 /home/runner/work/llm-File-sorter/llm-File-sorter/organizer.py
```

## systemd setup

1. Copy service and timer:

```bash
sudo cp /home/runner/work/llm-File-sorter/llm-File-sorter/fileagent.service /etc/systemd/system/
sudo cp /home/runner/work/llm-File-sorter/llm-File-sorter/fileagent.timer /etc/systemd/system/
```

2. Edit `/etc/systemd/system/fileagent.service`:
   - `ExecStart` (python path + script path)
   - `User`

3. Reload and enable timer:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now fileagent.timer
```

4. Check status/logs:

```bash
systemctl status fileagent.timer
journalctl -u fileagent.service -f
```

## Switching from local Ollama to remote OpenAI-compatible endpoint

`organizer.py` already contains commented sections for OpenAI-compatible remote calls.

- Disable local Ollama import/call sections
- Enable OpenAI client sections
- Set your endpoint URL
- Keep tool-call format consistent with the current function signature

## Notes and limitations

- The prompt and sorting logic are opinionated and currently tuned for the author's file naming style.
- Files are processed one-by-one (`BATCH_SIZE = 1`) for reliability.
- There is no rollback operation after move.
- No test suite is included.

## Recommended modern alternatives

Because this project is aging, evaluate newer automation stacks if you need better reliability, observability, and maintainability:

- **OpenClaw** (recommended starting point)
- Other actively maintained LLM agent orchestration tools that support file workflows, retries, and structured outputs

## License

See `/home/runner/work/llm-File-sorter/llm-File-sorter/LICENSE`.
