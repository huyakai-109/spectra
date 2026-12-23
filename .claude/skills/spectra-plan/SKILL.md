---
description: Plan phase of a feature whose design people approved - the backend lead, frontend lead and DevOps engineer write tasks.md (tasks by area with files, dependencies, a test first and done-when), QA writes the test plan, system-architect reviews the plan, then the run stops so people review it (stop 2). Also plans a small low-risk change directly with --quick, or a bug fix with --bug (a failing test first, locked from the AI), without spec or design. Use when building step by step after `spectra approve <id> design`, or for a tiny fix.
argument-hint: "[feature] | --quick <small change> | --bug <the bug>"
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

## Bug lane (`--bug`)
Use it when the user reports that a feature that exists works wrong and the risk is low. The user opens it; never
switch a request to this lane on your own. Not for a new feature or a change of requirements, nor for a bug in
sign-in, permissions, payments, personal data, a migration or infrastructure: those go through `/spectra-specify`.
The fix starts with a test that fails because of the bug, and the AI may not change that test.
1. `python3 .claude/scripts/spectra.py new <slug> --bug --title "<the bug in one line>"`.
2. The lead of the area fills tasks.md as in the quick lane. Context: what happens, what should happen, how to
   reproduce; AC-1 is the correct behaviour. Test plan: the test that reproduces the bug (file :: name).
3. Lint, then a person approves with `spectra approve plan`. `/spectra-build` then writes the failing test first and
   records it with `spectra red <id> --test <file>` (verify must fail); the hook locks that file until the pull
   request is open, so the fix goes into the code. If the test itself is wrong, only a person can run
   `spectra unlock <id>`.
