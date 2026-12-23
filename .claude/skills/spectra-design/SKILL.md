---
description: Design phase of a feature whose spec.md people approved - project-manager and ux-designer write requirements.md (EARS requirements, acceptance criteria traced to spec.md), system-architect writes design.md (API contract, permissions, threat model, diagrams) with backend-lead designing the database changes (schema, migrations, ER diagram), then the run stops so people review it (stop 1). Use when building step by step after `spectra approve <id>`, or when the user asks for the requirements or the design of an approved spec.
argument-hint: "[feature: number or name; default the active one]"
allowed-tools: Bash(python3 *spectra.py *), Bash(python *spectra.py *), Bash(py *spectra.py *)
---

# Design (requirements.md + design.md, then stop 1)

Phase 2 of 4: spec -> **design** -> plan -> build. The spec is approved; this phase turns it into what the team
builds against, and stops so people can check it before anyone plans or codes.

1. No feature given: use the active one (`python3 .claude/scripts/spectra.py next --json` names it). Read
   `.claude/skills/spectra-run/SKILL.md` and follow its **Start**, **Loop**, **Questions during the run** and
   **Never** sections, with one limit: do only the actions whose `phase` in `next <id> --json` is `design`
   (`derive`, `derive-update`, `derive-fix`).
2. Stop when `next` says `wait-human` with `phase: design` (stop 1), or when the phase is no longer `design` (the
   feature was approved with `--no-stops`: tell the user `/spectra-plan <id>` or `/spectra-run <id>` goes on).
3. Tell the user, in their language:
   - what requirements.md and design.md contain, in a few lines (acceptance criteria; endpoints, data changes and
     their ER diagram, migrations, permissions, risks), and the decisions you took where spec.md was silent;
   - who checks what: the product owner reads **requirements.md** (are the acceptance criteria what the business
     wants?), a developer reads **design.md** (API, the database diagram and migrations, permissions, security);
   - the one command a person runs: `spectra approve design` (then `/spectra-plan`), or
     `spectra approve design --run` to let the AI go on by itself to the next stop.
