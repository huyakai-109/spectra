# Documentation map: Your product

Spec-driven development with the Spectra. Every file says in its front matter who writes it: `source: human` (people)
or `source: ai`. The AI changes a people-written file only with your confirmation; people review AI-written files in
pull requests.

| Folder / file | What it is | Written by |
|---|---|---|
| `product/vision.md` | vision, users, goals, scope | people (manager, PO) |
| `product/roadmap.md` | Now / Next / Later | people |
| `requirements/brs-<domain>.md` | business rules, processes, NFR, data and compliance per domain | people |
| `ux/` (optional) | designs and design system, when designers own UI/UX | people |
| `features/NNNN-slug/spec.md` | **what to build**: the only document people approve | people (+ architect) |
| `features/NNNN-slug/mockups/` | clickable HTML mockups of the core flows, part of the approved spec | people (+ ux-designer drafts) |
| `features/NNNN-slug/attempts/N/` | an earlier attempt people dropped (`restart`), kept with the reason | engine |
| `features/NNNN-slug/requirements.md` | EARS requirements and acceptance criteria traced to spec.md | AI |
| `features/NNNN-slug/design.md` (+ `contracts/`) | contract, data, threat model, observability | AI |
| `features/NNNN-slug/tasks.md` | tasks by area, test plan, release, rollback | AI |
| `features/NNNN-slug/report.md` | evidence, reviews, decisions and assumptions, PR, log | AI |
| `architecture/overview.md` | the system as built (arc42, C4) | AI, reviewed in PRs |
| `architecture/decisions/` | ADRs (MADR) | people decide; AI may propose |
| `capabilities/<name>.md` | what the system does today, per capability | AI |
| `operations/` | runbooks, SLOs, incident notes | AI drafts, people review |

Prompts and agent instructions are configuration, not documentation: they live in `.claude/`.
Release history: `CHANGELOG.md` at the repository root.

## Flow
1. `/spectra-specify` creates `features/NNNN-slug/spec.md` with you (no open questions left); people approve it:
   `spectra approve`. A whole first release: `/spectra-specify --mvp` writes `features/mvp.md` and one spec per feature,
   approved together with `spectra approve mvp`.
2. Design (`/spectra-design`): requirements.md and design.md. Stop 1: people check them, `spectra approve design`.
3. Plan (`/spectra-plan`): tasks.md. Stop 2: people check it, `spectra approve plan`.
4. Build (`/spectra-build`): code, verification, QA, reviews, living documents, and a pull request with auto-merge:
   GitHub merges it when the required checks pass. Add `--run` to an approval to let the AI go on by itself;
   `--no-stops` skips stops 1 and 2.
5. People deploy to production with the runbook in report.md.

## Definition of Done
- [ ] spec.md approved by people; every requirement traces to it
- [ ] Every acceptance criterion covered by passing automated tests, with evidence in report.md
- [ ] Verify command green, recorded by the engine; CI green
- [ ] QA done; code review with no open Important finding; security review for high risk
- [ ] Living documents updated: capabilities/, architecture/overview.md when the system changed
- [ ] Release notes, deploy and rollback steps in report.md
