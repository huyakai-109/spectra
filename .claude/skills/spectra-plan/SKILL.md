---
description: Plan phase of a feature whose design people approved - the backend lead, frontend lead and DevOps engineer write tasks.md (tasks by area with files, dependencies, a test first and done-when), QA writes the test plan, system-architect reviews the plan, then the run stops so people review it (stop 2). Also plans a small low-risk change directly with --quick, without spec or design. Use when building step by step after `spectra approve <id> design`, or for a tiny fix.
argument-hint: "[feature] | --quick <small change>"
allowed-tools: Bash(python3 *spectra.py *), Bash(python *spectra.py *), Bash(py *spectra.py *)
---

# Plan (tasks.md, then stop 2)

Phase 3 of 4: spec -> design -> **plan** -> build.

## Full lane
1. No feature given: use the active one (`python3 .claude/scripts/spectra.py next --json` names it). Read
   `.claude/skills/spectra-run/SKILL.md` and follow its **Start**, **Loop**, **Questions during the run** and
   **Never** sections, with one limit: do only the actions whose `phase` in `next <id> --json` is `plan` (`plan`,
   `plan-review`, `plan-fix`, and `gate` when the feature has no plan stop). If `next` names a design action, the
   design is not approved yet: tell the user to run `/spectra-design <id>` or to approve it.
2. Stop when `next` says `wait-human` with `phase: plan` (stop 2), or when the phase is `build` (no plan stop:
   `/spectra-build <id>` or `/spectra-run <id>` goes on).
3. Tell the user, in their language: the tasks by area, their order and parallel batches, the risky parts, the
   rollback, and the open findings of the plan review if any. A developer checks tasks.md; the one command is
   `spectra approve plan` (then `/spectra-build`), or `spectra approve plan --run` to let the AI build by itself.

## Quick lane (`--quick`)
Only for low-risk copy, config, an isolated bug or a small refactor; never authentication, payments, personal data,
migrations or infrastructure.
1. `python3 .claude/scripts/spectra.py new <slug> --quick --title "<title>"`.
2. The lead of the area (`backend-lead`, `frontend-lead` or `devops-engineer`) fills tasks.md: Context (the request
   in the user's words, 1-3 criteria as "- AC-n: Given ..., when ..., then ...", why it is safe), Tasks with Area,
   Test plan (a bug starts with a failing test), Verify, Risks and rollback.
3. `python3 .claude/scripts/spectra.py lint <id>` must show 0 errors. A person approves with `spectra approve plan`
   (`--run` to let the AI build it). Then `/spectra-build`.
