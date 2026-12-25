---
description: Set up spec-driven development in a repository - the docs/ layout with people-written documents (product/vision.md, product/roadmap.md, requirements/brs-<domain>.md, optional ux/) and AI-written ones (architecture/overview.md with conventions, capabilities/, operations/), area rules for the leads, CI gates and the auto-merge prerequisites. Use when starting a new product, adopting the kit in an existing repository or reorganising an existing docs/ folder, or refreshing the architecture overview.
argument-hint: "[idea or links] | product | architecture | setup | migrate-docs"
allowed-tools: Bash(python3 *spectra.py *), Bash(python *spectra.py *), Bash(py *spectra.py *)
---

# Discover (repository setup and baseline)

**Preflight.** If `.claude/spectra.toml` does not exist:
1. Ask the user once (AskUserQuestion): chat language, document language, the verify command (lint + type check +
   tests; must exit non-zero on failure; may stay empty for an empty repository), and how a finished feature lands:
   auto-merge when CI is green (recommended) or a draft PR that people merge.
2. Run `python3 ".claude/scripts/spectra.py" init --set language.chat=<chat> --set language.docs=<docs>
   --set "commands.verify=<command>" --set autonomy.merge=<auto|human>`. On Windows without `python3`: `python` or `py -3`.

Then `python3 .claude/scripts/spectra.py doctor`. If the hooks are not running, stop and tell the user the guardrails are off and how
to fix it (guide/reference.md, "Install in a project").

Run the phases in order, or only the one named in the arguments. `docs/README.md` is the map: who writes what.

## Phase 1: People's documents (you help, they decide)
`docs/product/vision.md`, `docs/product/roadmap.md` and `docs/requirements/brs-<domain>.md` (template
`.claude/templates/docs/brs.md`) are written by people (`source: human`). If they are empty, offer help: interview the user
(AskUserQuestion, at most 2 rounds of 4 questions), let `project-manager` draft the vision, roadmap and
BRS, show the drafts, and write them only with the user's confirmation (the guard asks).
If designers own UI/UX, create `docs/ux/` from `.claude/templates/docs/ux.md`.

## Phase 2: Architecture overview (AI-written) -> docs/architecture/overview.md
1. `system-architect` documents the system as it is (for existing code, the Explore agent spawned with
   `model: sonnet` maps it first), or for a new product proposes 2-3 options per major choice; the user decides and the
   decision becomes an ADR in `docs/architecture/decisions/NNNN-title.md` (people accept ADRs; AI writes `proposed`).
   The architect draws the system design in overview.md in the kit's drawing style
   (`.claude/references/architecture/diagrams.md`: the style is fixed, the content is only what this system has): context,
   containers (an `spectra-draw` spec; run `python3 .claude/scripts/spectra.py draw`), 2-4 runtime sequences and deployment;
   backend-lead the data model. Lint warns when one is missing or a drawing is out of date. Show them to the user: they are the quickest way to
   check that the AI understood the system.
2. One after another ("N/A" for an area the product does not have): `backend-lead` "Backend conventions";
   `frontend-lead` "Frontend conventions"; `devops-engineer` "Deployment", "Delivery pipeline", "Operations"
   and `docs/operations/`; `qa-engineer` the "Test strategy".
3. **Area rules.** Rules live in one folder per area: `.claude/rules/backend/`, `frontend/`, `infra/`. The kit ships
   the team standard (`backend/architecture.md`, `coding-standards.md`, `testing.md`; `frontend/react.md`,
   `data.md`, `testing.md`); do not rewrite it. Each lead adds only what this repository does differently or additionally, in
   `<area>/project.md` from `.claude/templates/rules/area-rule.md` (under 60 lines, real `paths:`), and deletes the
   folder of a stack the repository does not use. The user confirms the write (`.claude/` is protected).
4. `security-reviewer` reviews the Security section; the architect applies Critical and High findings.
5. `python3 .claude/scripts/spectra.py lint architecture` must show 0 errors. People review it in the pull request.

## Phase 3: Production setup (once per repository)
1. Offer `python3 .claude/scripts/spectra.py init --ci`: spectra-check, security and claude-review workflows, PR template, CODEOWNERS.
2. Give the user the GitHub steps only they can do (guide/reference.md, "CI and auto-merge"): a ruleset on the default branch that
   requires pull requests and the status checks `spectra-check / spectra-gate`, `spectra-check / verify`, `security / secrets`,
   `security / sast`, `security / dependency-review`; "Allow auto-merge" in the repository settings when
   `[autonomy].merge = "auto"` (a required human approval would make every PR wait for a person); real owners in
   CODEOWNERS for `docs/product/`, `docs/requirements/`, `.github/`, `.claude/`.
3. Optionally limit each lead to its folders with `[areas]` and tune `[autonomy]` in `.claude/spectra.toml`.

## migrate-docs: an existing docs/ folder
Map it with the user before moving anything (show the plan, then `git mv` with their confirmation): ADRs ->
`docs/architecture/decisions/`; business requirements (BRS) -> `docs/requirements/brs-<domain>.md`; roadmap ->
`docs/product/roadmap.md`; feature specs written by people -> `docs/features/NNNN-slug/spec.md`; technical design of
the system -> `docs/architecture/overview.md`; UI/UX designs -> `docs/ux/`; reports -> the feature's report.md or
`CHANGELOG.md`; prompts -> `.claude/` (agents, skills, rules). Mark people's files `source: human`.

Next: a feature's spec.md with `/spectra-specify` (a whole first release: `/spectra-specify --mvp`), then a person approves it
with `spectra approve` (`spectra approve mvp` for an MVP). This skill writes no application code.
