# claude-statusline-usage

A Claude Code statusline script that displays context window usage and subscription rate-limit burn inline in the terminal.

## Preview

![Statusline preview](img/statusline.png)

## What it does

`src/statusline.sh` renders two lines:

- **Line 1:** active model, current folder, git branch
- **Line 2:** context window fill bar · usage rate-limit bar · weekly rate-limit bar

Context is always shown. Usage and weekly bars come from the `rate_limits` data Claude Code passes to the statusline (Claude Code 2.1.80+, subscription plans); they appear once the session has received its first API response.

## Requirements

- `bash`, `jq`, `git`, `awk` (standard on Linux/macOS)
- Claude Code 2.1.80 or newer (for the usage and weekly bars)

## Setup

Run:

```bash
make setup
```

This copies `src/statusline.sh` to `~/.claude/statusline.sh` and registers it in `~/.claude/settings.json` (and creates a `.venv/` for dev tooling).

For reference, the entry `make setup` writes to `~/.claude/settings.json` is:

```json
{
  "statusLine": {
    "type": "command",
    "command": "bash ~/.claude/statusline.sh"
  }
}
```

## Usage

### Statusline script

Test it manually:

```bash
make print
# or
echo '{"model":{"display_name":"claude-sonnet-4-6"},"context_window":{"used_percentage":42,"context_window_size":200000},"rate_limits":{"five_hour":{"used_percentage":30,"resets_at":1773064800},"seven_day":{"used_percentage":12,"resets_at":1773360000}}}' | bash src/statusline.sh
```

Run the unit test suite:

```bash
make test
```

## Configuration

| Variable     | Default   | Description                   |
|--------------|-----------|-------------------------------|
| `GIT_BRANCH` | _(unset)_ | Override git branch detection |

## Project structure

```
src/
  statusline.sh          Claude Code statusline script
  setup.sh               installs the script and registers it in settings.json
  render_screenshot.py   regenerates img/statusline.png
tests/
  test_statusline.py     pytest suite
```
