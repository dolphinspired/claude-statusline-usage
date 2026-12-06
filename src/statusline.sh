#!/usr/bin/env bash
set -euo pipefail

readonly RESET=$'\033[0m'
readonly BLUE=$'\033[34m'
readonly WHITE=$'\033[97m'
readonly CYAN=$'\033[36m'
readonly RED=$'\033[31m'
readonly GREEN=$'\033[32m'
readonly GRAY=$'\033[90m'
readonly BOLD=$'\033[1m'
readonly MAGENTA=$'\033[95m'

# build_bar <pct> <fill_color>: outputs a colored 10-block progress bar
build_bar() {
  local -r pct=$1
  local -r fill_color=$2
  local -r width=10
  local -r filled=$(( pct * width / 100 ))
  local -r empty=$(( width - filled ))
  local bar=""
  local i
  if [[ $filled -gt 0 ]]; then
    bar+="${fill_color}"
    for ((i = 0; i < filled; i++)); do bar+="█"; done
    bar+="${RESET}"
  fi
  if [[ $empty -gt 0 ]]; then
    bar+="${GRAY}"
    for ((i = 0; i < empty; i++)); do bar+="░"; done
    bar+="${RESET}"
  fi
  printf '%s' "$bar"
}

# format_token_count <n>: compact token count, e.g. "200K", "1M", "1.5M"
format_token_count() {
  awk -v n="$1" 'BEGIN {
    if (n >= 1000000) { s = sprintf("%.1f", n / 1000000); sub(/\.0$/, "", s); print s "M" }
    else { printf "%dK\n", int(n / 1000 + 0.5) }
  }'
}

# Reset timestamps are formatted with jq rather than `date`, because `date -d`
# and the `%-m` no-pad flag are GNU-only and fail on BSD/macOS. Claude Code
# sends `resets_at` as epoch seconds; ISO-8601 UTC strings are also accepted.
# jq's localtime yields [year, month(0-based), mday, hour, min, sec, wday, yday]
# in local time.
readonly JQ_RESET_LOCALTIME='
  if test("^[0-9]+(\\.[0-9]+)?$") then tonumber
  else (sub("\\.[0-9]+";"") | sub("([+-][0-9]{2}:[0-9]{2})$|Z$";"") + "Z")
    | (try fromdateiso8601 catch empty)
  end
  | floor | localtime'

# format_session_reset <ts>: local time, e.g. "2pm", "11am"
format_session_reset() {
  local -r ts="$1"
  if [[ -z "$ts" ]]; then return 0; fi
  printf '%s' "$ts" | jq -rR "$JQ_RESET_LOCALTIME"'
    | .[3] as $hour
    | ((if $hour % 12 == 0 then 12 else $hour % 12 end) | tostring)
      + (if $hour < 12 then "am" else "pm" end)
  ' 2>/dev/null
}

# format_week_reset <ts>: local date, e.g. "3/6", "12/31"
format_week_reset() {
  local -r ts="$1"
  if [[ -z "$ts" ]]; then return 0; fi
  printf '%s' "$ts" | jq -rR "$JQ_RESET_LOCALTIME"'
    | ((.[1] + 1) | tostring) + "/" + (.[2] | tostring)
  ' 2>/dev/null
}

# rate_limit_section <label> <color> <used_pct> <reset_text>: a labeled bar
# with the percentage rounded and clamped to 0-100, plus an optional reset tag.
rate_limit_section() {
  local -r label="$1"
  local -r color="$2"
  local -r reset="$4"
  local pct
  pct="$(awk -v p="$3" 'BEGIN { p = int(p + 0.5); if (p > 100) p = 100; if (p < 0) p = 0; print p }')"
  local section
  section="${BOLD}${WHITE}${label}${RESET} $(build_bar "$pct" "$color") ${WHITE}${pct}%${RESET}"
  if [[ -n "$reset" ]]; then
    section+=" ${GRAY}[${reset}]${RESET}"
  fi
  printf '%s' "$section"
}

_main() {
  local -r input="$(cat)"

  local -r model="$(printf '%s' "$input" | jq -r '.model.display_name // .model.id // "Claude"')"
  local cwd
  cwd="$(printf '%s' "$input" | jq -r '.workspace.current_dir // .cwd // ""')"
  cwd="${cwd:-$PWD}"

  local -r folder="$(basename "$cwd")"
  local -r context_pct="$(printf '%s' "$input" | jq -r '.context_window.used_percentage // empty')"
  local -r ctx_size="$(printf '%s' "$input" | jq -r '.context_window.context_window_size // 0')"

  # Git branch — use GIT_BRANCH env var if set (even to empty); otherwise detect via git
  local branch=""
  if [[ -n "${GIT_BRANCH+x}" ]]; then
    branch="$GIT_BRANCH"
  elif git -C "$cwd" rev-parse --git-dir > /dev/null 2>&1; then
    branch="$(git -C "$cwd" symbolic-ref --short HEAD 2>/dev/null \
      || git -C "$cwd" rev-parse --short HEAD 2>/dev/null \
      || true)"
  fi

  # --- Line 1: model / folder / branch ---
  local line1="${BLUE}[${WHITE}${model}${BLUE}]${RESET} 📁 ${CYAN}${folder}${RESET}"
  if [[ -n "$branch" ]]; then
    line1+=" ${RED}(${branch})${RESET}"
  fi

  # --- Context section ---
  local ctx_section
  if [[ -n "$context_pct" ]] && [[ "$ctx_size" -gt 0 ]] 2>/dev/null; then
    local -r ctx_bar="$(build_bar "$context_pct" "$CYAN")"
    ctx_section="${BOLD}${WHITE}Context${RESET} ${ctx_bar} ${WHITE}${context_pct}%${RESET}"
    ctx_section+=" ${GRAY}[$(format_token_count "$ctx_size")]${RESET}"
  else
    ctx_section="${BOLD}${WHITE}Context${RESET} ${GRAY}░░░░░░░░░░${RESET} ${GRAY}--%${RESET}"
  fi

  # --- Rate limits (Claude Code includes these once the session has seen an API response) ---
  local -r session_util="$(printf '%s' "$input" | jq -r '.rate_limits.five_hour.used_percentage // empty')"
  local -r session_reset_ts="$(printf '%s' "$input" | jq -r '.rate_limits.five_hour.resets_at // empty')"
  local -r week_util="$(printf '%s' "$input" | jq -r '.rate_limits.seven_day.used_percentage // empty')"
  local -r week_reset_ts="$(printf '%s' "$input" | jq -r '.rate_limits.seven_day.resets_at // empty')"

  local session_section=""
  if [[ -n "$session_util" ]]; then
    session_section="$(rate_limit_section Usage "$MAGENTA" "$session_util" "$(format_session_reset "$session_reset_ts")")"
  fi

  local week_section=""
  if [[ -n "$week_util" ]]; then
    week_section="$(rate_limit_section Week "$GREEN" "$week_util" "$(format_week_reset "$week_reset_ts")")"
  fi

  # --- Assemble line 2: Context always present; Usage + Week appended if available ---
  local line2="$ctx_section"
  if [[ -n "$session_section" ]]; then
    line2+=" ${GRAY}•${RESET} ${session_section}"
  fi
  if [[ -n "$week_section" ]]; then
    line2+=" ${GRAY}•${RESET} ${week_section}"
  fi

  printf "%s\n%s\n" "$line1" "$line2"
}

_main "$@"
