---
description: Run a feature on its own from the spec.md people approved, up to the next stop - design (requirements.md + design.md, stop 1), plan (tasks.md, stop 2), then the build by the area leads with recorded verification, QA, read-only reviews, fix loops, living documents and a pull request with auto-merge. A feature approved with --no-stops runs straight to the pull request. Use when `spectra approve <id> ... --run` starts it, or to resume a paused run.
argument-hint: "[feature: number or name; default the active one]"
allowed-tools: Bash(python3 *spectra.py *), Bash(python *spectra.py *), Bash(py *spectra.py *)
---

# Run (from the approved spec.md, up to the next stop)

You are the orchestrator. Agents do the work; the engine decides the next step and keeps the gates.
The user is not watching: do not ask them questions until the run stops (see "Stop").
A feature goes spec -> design -> plan -> build. Each step `next` returns has a `phase`; the phase skills
(`/spectra-design`, `/spectra-plan`, `/spectra-build`) follow this file for one phase at a time. By default a run stops for
people after design (stop 1) and after plan (stop 2); `[autonomy].stops` and `spectra approve --no-stops` change that.
`docs/features/<id>-<slug>/spec.md` was written and approved by people: it is the source of truth. Never edit it,
`docs/product/`, `docs/requirements/` or `docs/ux/` (the guard asks the user, who is not there).

## Start
0. No feature given: `python3 .claude/scripts/spectra.py next --json` names the active one (`change`, e.g. `0003-approval`); use its
   number as `<id>` below.
1. `python3 .claude/scripts/spectra.py autopilot start <id>` (Windows without `python3`: `python` or `py -3`). If it refuses
   (spec.md not approved by a person), tell the user why and stop.
2. Read spec.md, `docs/README.md`, `docs/product/vision.md`, the relevant `docs/requirements/brs-*.md`,
   `docs/architecture/overview.md` and its ADRs. When resuming, read report.md > Decisions and assumptions and
   Autopilot log first.
3. If on a protected branch, create `feat/<id>-<slug>`. If the feature has `attempts/` and you are on the branch an
   attempt names, start a new branch from the base branch (`feat/<id>-<slug>-<attempt+1>`). Commit at the end of each step that changed files
   (`feat(<id>): ...`, `test(<id>): ...`); push only in `open-pr`.

## Loop
Run `python3 .claude/scripts/spectra.py next <id> --json`, do the action, repeat. Never skip ahead of the engine.

| action | what to do |
|---|---|
| `derive` | Run its commands. `project-manager` writes requirements.md from spec.md (EARS, acceptance criteria, Traceability to spec.md sections, capabilities + Spec delta, risk); `ux-designer` its UX section; then `system-architect` writes design.md (contract, threat model, observability, diagrams) and `backend-lead` its "Data changes" (schema, migration plan, erDiagram), reviewed by the architect; for medium and high risk the affected leads add Feasibility review notes. Each sets `status: draft` when complete. |
| `next-slice` | Run its command: the policy lets you go on with the next slice without the user. |
| `derive-update` | People changed spec.md (or its mockups) after the derive. Show the owners the diff; they update requirements.md, design.md and tasks.md (new or changed work as unticked tasks, in the current or a later slice). Then run its command. |
| `derive-fix` | Give the listed errors to the owning agent. Answer from spec.md; if spec.md does not say, decide inside its intent and record it under Decisions and assumptions. |
| `plan` | Run its commands. Spawn `backend-lead`, `frontend-lead`, `devops-engineer` (only the areas the design touches), each with `model: opus`, one after another on tasks.md: tasks with Area, Files, Depends on, Test first, Done when, and `Slice:` when spec.md has Slices. Then `qa-engineer` writes the Test plan. |
| `plan-review` | `system-architect` reviews tasks.md against design.md and writes "Plan review" (`- [Important|Nit] ... - open|fixed`). High risk: also `security-reviewer`; you copy its findings. |
| `plan-fix` | Give the listed errors or open findings to the owning agent; mark findings `fixed` when done. |
| `gate` | Only for a feature without the plan stop. Run `python3 .claude/scripts/spectra.py gate <id>`. It refuses unless every policy condition holds. |
| `build` | Spawn one owner per batch **in the same message** (they run in parallel): the batch's tasks, their acceptance criteria, the contract from design.md, the verify command. Each owner builds test-first and ticks its tasks (`- [x]`). When `isolation` is `worktree`, spawn each owner with isolation worktree, then merge their branches into the feature branch (the owner of a conflicting file resolves it). Run the tests yourself after the wave. |
| `red` | Bug lane, before any fix: the owning lead writes one test that reproduces the bug and commits it, then run the command with that file (`red <id> --test <file>`). It must report that verify fails; if verify passes, the test does not show the bug: rewrite it. From then on the test is locked: fix the code, never the test. |
| `verify` | Run its command (`verify --record`). Never type `verify:` yourself. |
| `ui-check` | `ux-designer` with the browser tool (Playwright MCP): the built UI next to each mocked screen and state, screenshots in the feature's `screens/`, the UI check table in report.md, `ui_check: pass|fail`. No browser tool or the app will not start: `ui_check: skipped` and `ui_check_reason`. |
| `qa` | `qa-engineer`: Verification rows per AC, exploratory testing, `qa: pass|fail`. |
| `review` | In one message: `code-reviewer`; `system-architect` if architecture, contracts or data changed; `security-reviewer` for high risk, auth, personal data, secrets, infra or new dependencies; `verifier` when the detail names it (give it only the feature folder path, not the build history). Confirm each Important finding, write the Review table (`.claude/references/review-checklist.md`), set `review: done` and `open_issues`. |
| `security-review` | `security-reviewer`; set `security_review: done` only with no open Critical or High finding. |
| `fix` | Send the failure to the lead that owns the files; then verify --record, then repeat QA or re-review only what changed; update the Review rows to `fixed` and `open_issues`. Rework after a rejection: set `rework: done` when fixed. |
| `deliver-prep` | For each item in `missing`: `project-manager` checks acceptance against spec.md, writes release notes and merges the Spec delta into `docs/capabilities/<capability>.md` (`python3 .claude/scripts/spectra.py capability <name>` if new) and adds the change id; `devops-engineer` writes the deploy and rollback runbook in Release; `system-architect` updates `docs/architecture/overview.md` (and proposes an ADR) when the system changed. |
| `open-pr` | Commit, `git push -u origin feat/<id>-<slug>`, then `gh pr create` (add `--draft` only if the detail says DRAFT) with the pull request template (`Spectra-Change: <id>`, links to spec, requirements, design, tasks, report; the Decisions and assumptions table). Save the link in report.md `pr:`. A Jira key in the detail goes at the start of the PR title and every commit message. Without `gh`, write the PR text into report.md and block. |
| `ship` | Run `python3 .claude/scripts/spectra.py ship <id>`: it checks readiness and the base branch's required checks, marks the PR ready and enables auto-merge. If it refuses, block with its reason. |
| `wait-merge` | MVP queue: this feature's PR waits for its checks. Run its command (it waits up to about 8 minutes), then `next` again. |
| `next-feature` | MVP queue: this feature is merged. Run its command; it names the next feature. `git checkout` the base branch and `git pull`, create `feat/<id>-<slug>` for the new feature, read its spec.md (and the specs it builds on), then go on with the loop using the new id. |
| `wait-human`, `blocked`, `done` | Stop (below). After a slice, the stop is planned: people try the slice and continue, change the spec or restart. |

## Questions during the run
- spec.md is silent but its intent is clear: decide without the user. Business questions -> `project-manager`,
  technical questions -> `system-architect`. Record each in report.md > "Decisions and assumptions"
  (who, what, why); people review them in the PR.
- spec.md contradicts itself, conflicts with a BRS rule or an accepted ADR, or misses something the team cannot
  reasonably decide (money, legal, security trade-offs, a new external service): run
  `python3 .claude/scripts/spectra.py autopilot block <id> --reason "<exact question with options>"` and stop.
- A guard that answers "ask" or "deny" is a boundary, not an obstacle: never work around it; block with the reason.

## Never
Approve or accept (the spec, the design, the plan, a slice), restart, edit spec.md, its mockups or other people-written documents, change requirements.md, design.md or
contracts/ after the gate without going through it again, weaken or skip tests, push to a protected branch, merge
by any other way than `ship`, or deploy.

## Stop
When `next` says `wait-human`, `blocked` or `done` (the Stop hook also enforces this), tell the user in their
language. At stop 1 (`phase: design`): what requirements.md and design.md say, that the product owner checks
requirements.md and a developer checks design.md, and the command `spectra approve <id> design` (`--run` to go on by
itself). At stop 2 (`phase: plan`): the tasks by area and their order, that a developer checks tasks.md, and
`spectra approve <id> plan` (`--run`). At the end: what was built, the PR link and whether auto-merge is on, verification, QA and review results, the
decisions and assumptions from report.md, and the one thing they must do next (answer a blocker, or deploy after
the merge with the runbook). Rerun `/spectra-run <id>` to resume.
