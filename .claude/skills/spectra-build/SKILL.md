---
description: Build phase of a feature whose plan (tasks.md) people approved - the area leads build the tasks test-first in parallel, the engine records verification, QA checks every acceptance criterion, the UI check against the mockups, read-only reviews (code, architecture, security) and an independent verifier with fix rounds, then acceptance check, living specs, release notes, the deploy and rollback runbook, and the pull request with auto-merge. Use when building step by step after `spectra approve <id> plan`, or to resume the build of a feature.
argument-hint: "[feature: number or name; default the active one]"
allowed-tools: Bash(python3 *spectra.py *), Bash(python *spectra.py *), Bash(py *spectra.py *)
---

# Build (code, verify, QA, review, deliver, pull request)

UI check (`ui-check`, after verify, for features with mockups or frontend tasks): `ux-designer` opens the built app and the mockups with the browser tool (Playwright MCP from `.mcp.json`), saves the screenshots in the feature's `screens/` and fills report.md > UI check. `ui_check: fail` is fixed like failed QA (frontend-lead, at most 3 rounds, then ask). No browser tool or the app will not start: `ui_check: skipped` with `ui_check_reason`, and the pull request body says why.

Phase 4 of 4: spec -> design -> plan -> **build**. tasks.md is approved, so code edits are open for this feature.

1. No feature given: use the active one (`python3 .claude/scripts/spectra.py next --json` names it). Read
   `.claude/skills/spectra-run/SKILL.md` and follow its **Start**, **Loop**, **Questions during the run**,
   **Never** and **Stop** sections, with one limit: do only the actions whose `phase` in `next <id> --json` is
   `build` (`red`, `build`, `verify`, `ui-check`, `qa`, `review`, `security-review`, `fix`, `next-slice`, `deliver-prep`,
   `open-pr`, `ship`). If `next` names a design or plan action, the documents changed after approval: stop and tell the user
   which stop to pass again.
2. Commits: one per finished task or fix (`feat(<id>): ...`, `test(<id>): ...`) on `feat/<id>-<slug>`; never on a
   protected branch.
3. `check` and `deliver-prep` list files changed outside tasks.md: the owning lead names each one and why under
   report.md > Decisions and assumptions (or reverts it).
4. A lead reports a **Deviation** (the contract or the plan cannot work as written): stop and explain it. A different
   approach means updating design.md or tasks.md, which reopens that stop for people; anything against spec.md goes
   to the user.
5. `[autonomy].merge = "human"`, or `[autonomy].human_review` covers this feature's risk: after delivery prep, show the project-manager's acceptance recommendation and ask
   the user to run `spectra accept <id>` themselves (or `spectra accept <id> --reject "reason"`; a rejection becomes rework
   when this skill or `/spectra-run` runs again).
6. Stop when `next` says `wait-human` (a slice to try, an acceptance), `blocked` or `done`. Production deploy is a
   person's action: hand over the runbook in report.md > Release (ordered steps, migrations, what to watch after
   deploy, rollback) and do not run it.
