# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

**Skills:** Load the `/python` skill — it covers venv setup, pyright, testing patterns, and code design conventions.

## Purpose

Tooling repo for a Claude Code statusline that displays subscription usage metrics inline in the terminal. Shows context window usage and size, session rate-limit burn, and weekly rate-limit burn.

## Environment

Python venv at `.venv/` for dev tooling (pytest, Pillow). Activate with `source .venv/bin/activate` or prefix commands with `.venv/bin/`.

```bash
# Install dev dependencies
pip install -r requirements.txt
```

Test the statusline script manually:

```bash
echo '{}' | bash src/statusline.sh
```

## Architecture

### Data source

Everything comes from the statusline JSON Claude Code writes to stdin of `src/statusline.sh` at render time. No network calls, no cache, no external tools beyond `jq`/`awk`/`git`.

Fields read:

```json
{
  "model": { "display_name": "Opus 5.5", "id": "..." },
  "workspace": { "current_dir": "/path" },
  "context_window": { "used_percentage": 8, "context_window_size": 1000000 },
  "rate_limits": {
    "five_hour": { "used_percentage": 1,  "resets_at": 1796589600 },
    "seven_day": { "used_percentage": 88, "resets_at": 1796659200 }
  }
}
```

- `used_percentage` is 0–100 (may be fractional; rounded and clamped).
- `resets_at` is epoch seconds; ISO-8601 strings are also accepted.
- `rate_limits` needs Claude Code 2.1.80+ and is absent until the session's first API response; its sections are omitted while missing.

### Statusline output

Two lines:

- **Line 1:** `[Model] 📁 folder (branch)`
- **Line 2:** `Context [cyan_bar] N% [size]` · `Usage [magenta_bar] N% [reset_time]` · `Week [green_bar] N% [reset_date]`

Usage and Week sections only appear when `rate_limits` is present. Context size renders as a muted `[200K]` / `[1M]` tag after the percentage.

## Regenerating the README screenshot

```bash
.venv/bin/python3 src/render_screenshot.py   # run from repo root
```

Update the sample model name or utilization values inside the script as needed.
