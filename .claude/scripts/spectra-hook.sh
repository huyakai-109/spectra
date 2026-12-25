#!/bin/sh
# Spectra hook launcher: finds a working Python 3.9+ (python3, python, py -3) and runs the engine hook.
# Windows: "python3" is often the Microsoft Store stub that exits silently - each candidate is test-run first.
# Without Python, the guard cannot check anything, so it says so instead of failing open in silence.
DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
EVENT="${1:-pre}"
INPUT=$(cat)

try_py() {
  "$@" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' >/dev/null 2>&1 || return 1
  printf '%s' "$INPUT" | "$@" "$DIR/spectra.py" hook "$EVENT"
  exit $?
}

if [ -n "$SPECTRA_PYTHON" ]; then try_py $SPECTRA_PYTHON; fi
command -v python3 >/dev/null 2>&1 && try_py python3
command -v python >/dev/null 2>&1 && try_py python
command -v py >/dev/null 2>&1 && try_py py -3

MSG="Python 3.9+ was not found (tried \$SPECTRA_PYTHON, python3, python, py -3), so the Spectra guardrails cannot check this action. Install Python 3.9+ or set SPECTRA_PYTHON, then restart Claude Code."
if [ "$EVENT" = "stop" ] || [ "$EVENT" = "post" ]; then
  exit 0
fi
if [ "$EVENT" = "start" ]; then
  echo "[Spectra] WARNING: $MSG Tell the user the guardrails are OFF."
  exit 0
fi
if printf '%s' "$INPUT" | grep -Eq '"tool_name"[[:space:]]*:[[:space:]]*"(Read|Grep|Glob|LS)"'; then
  exit 0
fi
printf '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"ask","permissionDecisionReason":"[spectra] %s"}}\n' "$MSG"
exit 0
