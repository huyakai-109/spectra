---
description: Show where every Spectra change stands and the next step, and check that the guardrails are really running (Python, config, hooks, CI workflows, CODEOWNERS, permission rules). Use when the user asks for status, progress, the next step, or whether the kit works on this machine.
argument-hint: "[change id]"
allowed-tools: Bash(python3 *spectra.py *), Bash(python *spectra.py *), Bash(py *spectra.py *)
---

# Status and health

1. Run `python3 .claude/scripts/spectra.py status`, `python3 .claude/scripts/spectra.py autopilot status` and `python3 .claude/scripts/spectra.py doctor` (on Windows without `python3`: `python` or
   `py -3`). If `.claude/spectra.toml` does not exist, offer `/spectra-discover`.
2. If a change id is given, also run `python3 .claude/scripts/spectra.py check <id> --stage review`, `python3 .claude/scripts/spectra.py lint <id>`
   and `python3 .claude/scripts/spectra.py trace <id>`.
3. Explain in the user's language: the active change and its stage, an autopilot run that is waiting, blocked or
   stalled (with the reason and the decisions in report.md), the single next step (and who does it: the user
   for approvals and acceptance), and every FAIL or warn line from doctor with how to fix it.
4. If the hooks are not active, say clearly that the guardrails are off on this machine and point to README,
   guide/reference.md, "Install in a project".
