"""
Unit tests for src/statusline.sh.

Run with: make test
"""

import json
import os
import re
import subprocess
from datetime import datetime

SCRIPT = "./src/statusline.sh"

ANSI_ESCAPE = re.compile(r"\x1b\[[0-9;]*m")


def strip_ansi(text: str) -> str:
    return ANSI_ESCAPE.sub("", text)


def run_script(
    stdin_data: dict,
    extra_env: dict | None = None,
) -> tuple[str, str]:
    env = {**os.environ, "TZ": "UTC"}
    env.pop("GIT_BRANCH", None)  # prevent ambient env from leaking into tests
    if extra_env:
        env.update(extra_env)

    result = subprocess.run(
        ["bash", str(SCRIPT)],
        input=json.dumps(stdin_data),
        capture_output=True,
        text=True,
        env=env,
    )
    lines = result.stdout.splitlines()
    while len(lines) < 2:
        lines.append("")
    return strip_ansi(lines[0]), strip_ansi(lines[1])


def epoch(iso: str) -> int:
    return int(datetime.fromisoformat(iso).timestamp())


def make_rate_limits(
    session_pct: float | None = 45,
    week_pct: float | None = 12,
    session_resets_at: int | str = epoch("2026-03-03T14:00:00+00:00"),
    week_resets_at: int | str = epoch("2026-03-06T00:00:00+00:00"),
) -> dict:
    """Statusline stdin carrying Claude Code's `rate_limits` block."""
    return {
        "rate_limits": {
            "five_hour": {"used_percentage": session_pct, "resets_at": session_resets_at},
            "seven_day": {"used_percentage": week_pct, "resets_at": week_resets_at},
        }
    }



# ---------------------------------------------------------------------------
# Line 1
# ---------------------------------------------------------------------------

class TestLine1:
    def test_model_display_name(self):
        line1, _ = run_script({"model": {"display_name": "claude-opus-4-6"}})
        assert "claude-opus-4-6" in line1

    def test_model_id_fallback(self):
        line1, _ = run_script({"model": {"id": "claude-sonnet-4-6"}})
        assert "claude-sonnet-4-6" in line1

    def test_model_default_fallback(self):
        line1, _ = run_script({})
        assert "Claude" in line1

    def test_model_in_brackets(self):
        line1, _ = run_script({"model": {"display_name": "TestModel"}})
        assert "[TestModel]" in line1

    def test_folder_shown(self, tmp_path):
        line1, _ = run_script({"workspace": {"current_dir": str(tmp_path)}})
        assert tmp_path.name in line1

    def test_folder_icon(self):
        line1, _ = run_script({})
        assert "📁" in line1

    def test_git_branch_shown(self):
        line1, _ = run_script({}, extra_env={"GIT_BRANCH": "main"})
        assert "(main)" in line1

    def test_no_branch_outside_git(self):
        line1, _ = run_script({}, extra_env={"GIT_BRANCH": ""})
        assert "(" not in line1


# ---------------------------------------------------------------------------
# Line 2 — Context section
# ---------------------------------------------------------------------------

class TestContextSection:
    def test_context_label_always_present(self):
        _, line2 = run_script({})
        assert "Context" in line2

    def test_context_percentage_shown(self):
        stdin = {"context_window": {"used_percentage": 42, "context_window_size": 200000}}
        _, line2 = run_script(stdin)
        assert "42%" in line2

    def test_context_size_thousands(self):
        stdin = {"context_window": {"used_percentage": 42, "context_window_size": 200000}}
        _, line2 = run_script(stdin)
        assert "42% [200K]" in line2

    def test_context_size_whole_millions(self):
        stdin = {"context_window": {"used_percentage": 42, "context_window_size": 1000000}}
        _, line2 = run_script(stdin)
        assert "42% [1M]" in line2

    def test_context_size_fractional_millions(self):
        stdin = {"context_window": {"used_percentage": 42, "context_window_size": 1500000}}
        _, line2 = run_script(stdin)
        assert "42% [1.5M]" in line2

    def test_missing_context_omits_size(self):
        _, line2 = run_script({})
        assert "[" not in line2

    def test_missing_context_shows_dash(self):
        _, line2 = run_script({})
        assert "--%"in line2

    def test_zero_ctx_size_treated_as_missing(self):
        stdin = {"context_window": {"used_percentage": 50, "context_window_size": 0}}
        _, line2 = run_script(stdin)
        assert "--%"in line2


# ---------------------------------------------------------------------------
# Line 2 — Usage section
# ---------------------------------------------------------------------------

class TestUsageSection:
    def test_usage_label_shown(self):
        _, line2 = run_script(make_rate_limits())
        assert "Usage" in line2

    def test_session_percentage(self):
        _, line2 = run_script(make_rate_limits(session_pct=45))
        assert "45%" in line2

    def test_session_fractional_percentage_rounded(self):
        _, line2 = run_script(make_rate_limits(session_pct=44.6))
        assert "45%" in line2

    def test_session_reset_pm(self):
        _, line2 = run_script(make_rate_limits(session_resets_at=epoch("2026-03-03T14:00:00+00:00")))
        assert "[2pm]" in line2

    def test_session_reset_am(self):
        _, line2 = run_script(make_rate_limits(session_resets_at=epoch("2026-03-03T09:00:00+00:00")))
        assert "[9am]" in line2

    def test_session_reset_noon(self):
        _, line2 = run_script(make_rate_limits(session_resets_at=epoch("2026-03-03T12:00:00+00:00")))
        assert "[12pm]" in line2

    def test_session_reset_iso_string(self):
        _, line2 = run_script(make_rate_limits(session_resets_at="2026-03-03T14:00:00.123456+00:00"))
        assert "[2pm]" in line2

    def test_session_reset_follows_local_timezone(self):
        stdin = make_rate_limits(session_resets_at=epoch("2026-03-03T14:00:00+00:00"))
        _, line2 = run_script(stdin, extra_env={"TZ": "America/New_York"})
        assert "[9am]" in line2

    def test_session_clamped_at_100(self):
        _, line2 = run_script(make_rate_limits(session_pct=150))
        assert "100%" in line2

    def test_session_clamped_at_0(self):
        _, line2 = run_script(make_rate_limits(session_pct=-10))
        assert "Usage ░░░░░░░░░░ 0%" in line2

    def test_session_absent_with_no_data(self):
        _, line2 = run_script({"rate_limits": {}})
        assert "Usage" not in line2

    def test_session_absent_without_rate_limits(self):
        _, line2 = run_script({})
        assert "Usage" not in line2

    def test_null_session_pct_omits_section(self):
        _, line2 = run_script(make_rate_limits(session_pct=None))
        assert "Usage" not in line2
        assert "Week" in line2


# ---------------------------------------------------------------------------
# Line 2 — Week section
# ---------------------------------------------------------------------------

class TestWeekSection:
    def test_week_label_shown(self):
        _, line2 = run_script(make_rate_limits())
        assert "Week" in line2

    def test_week_percentage(self):
        _, line2 = run_script(make_rate_limits(week_pct=12))
        assert "12%" in line2

    def test_week_reset_date(self):
        _, line2 = run_script(make_rate_limits(week_resets_at=epoch("2026-03-06T00:00:00+00:00")))
        assert "[3/6]" in line2

    def test_week_reset_no_leading_zero(self):
        _, line2 = run_script(make_rate_limits(week_resets_at=epoch("2026-03-01T00:00:00+00:00")))
        assert "[3/1]" in line2

    def test_week_clamped_at_100(self):
        _, line2 = run_script(make_rate_limits(week_pct=200))
        assert "100%" in line2

    def test_week_absent_with_no_data(self):
        _, line2 = run_script({"rate_limits": {}})
        assert "Week" not in line2

    def test_null_week_pct_omits_section(self):
        _, line2 = run_script(make_rate_limits(week_pct=None))
        assert "Week" not in line2
        assert "Usage" in line2


# ---------------------------------------------------------------------------
# Separators
# ---------------------------------------------------------------------------

class TestSeparators:
    def test_separator_present_with_rate_limits(self):
        _, line2 = run_script(make_rate_limits())
        assert "•" in line2

    def test_no_separator_with_no_data(self):
        _, line2 = run_script({"rate_limits": {}})
        assert "•" not in line2

    def test_two_separators_all_sections(self):
        stdin = {"context_window": {"used_percentage": 50, "context_window_size": 200000}}
        _, line2 = run_script({**stdin, **make_rate_limits()})
        assert line2.count("•") == 2
