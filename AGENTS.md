# AGENTS.md

Instructions for an AI coding agent (Claude Code, etc.) setting up this
statusline for a user. Follow these steps top to bottom. Do not skip
verification.

## What you are installing

A two-line Claude Code statusline:

- **Line 1:** active model, current folder, git branch
- **Line 2:** context window usage · session rate-limit burn · weekly rate-limit burn

The session and weekly bars read the `rate_limits` data Claude Code passes to
the statusline (Claude Code 2.1.80+, subscription plans). Until a session has
received its first API response, only the context section shows (this is
expected, not an error).

## Prerequisites

Check these are on `PATH` before proceeding:

- `bash`, `jq`, `git`, `awk` — standard on Linux; on macOS ensure `jq`
  is installed (`brew install jq`).

```bash
for c in bash jq git awk; do command -v "$c" >/dev/null || echo "MISSING: $c"; done
```

If any are missing, install them with the system package manager before
continuing.

## Step 1 — Get the repo

If you are not already inside a clone of this repo, clone it to a **permanent**
location the user is comfortable keeping (not a temp directory), then `cd` in:

```bash
git clone https://github.com/dolphinspired/claude-statusline-usage.git
cd claude-statusline-usage
```

The setup copies the script out of the repo, so the clone does not need to
stay — but keep it if the user may want to update later (see Updating below).

## Step 2 — Install the statusline

Run the setup script from the repo root. It copies the script into
`~/.claude/`, and registers (or offers to update) `statusLine` in
`~/.claude/settings.json`:

```bash
bash src/setup.sh "$PWD/src/statusline.sh" "$HOME/.claude/statusline.sh"
```

If a statusline is already configured with a different command, the script
prompts before changing it.

## Step 3 — Verify

1. Render the statusline directly. You should see a formatted line, not an
   error:

   ```bash
   echo '{}' | bash "$HOME/.claude/statusline.sh"
   ```

2. Confirm settings.json points at it:

   ```bash
   jq '.statusLine' "$HOME/.claude/settings.json"
   ```

   Expected shape:

   ```json
   {
     "type": "command",
     "command": "bash /home/<user>/.claude/statusline.sh"
   }
   ```

3. Tell the user to restart Claude Code (or open a new session) — the
   statusline appears at the bottom of the terminal.

## Updating

The script is a **copy**, so pull the repo and re-run Step 2 to get a newer
version:

```bash
git pull
bash src/setup.sh "$PWD/src/statusline.sh" "$HOME/.claude/statusline.sh"
```

## Configuration (optional)

This environment variable tunes behavior; the default is fine for most users.

| Variable     | Default   | Description                   |
|--------------|-----------|-------------------------------|
| `GIT_BRANCH` | _(unset)_ | Override git branch detection |

## Troubleshooting

- **No statusline at all** → settings.json not wired up. Re-run Step 2 and
  check `jq '.statusLine' ~/.claude/settings.json`.
- **Only the context section, no session/weekly bars** → the session has not
  received an API response yet (send a message), Claude Code is older than
  2.1.80 (`claude --version`), or the account is on API billing rather than a
  subscription plan, which has no rate limits to show.
- **`jq: command not found`** during setup → install `jq`, then re-run Step 2.
