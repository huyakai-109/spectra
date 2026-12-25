## Summary
<!-- What changes and why, in two or three lines. -->

Spectra-Change: <!-- the change number, e.g. 3 (or use a branch named feat/0003-slug) -->
Jira: <!-- the ticket key from spec.md, if any; also at the start of the title -->

## Documents
- Spec (people): `docs/features/NNNN-slug/spec.md`
- Mockups (people, if any): `docs/features/NNNN-slug/mockups/`
- Requirements, design, tasks (AI): `docs/features/NNNN-slug/requirements.md`, `design.md`, `tasks.md`
- Report (evidence, decisions and assumptions, autopilot log): `docs/features/NNNN-slug/report.md`

## Checklist
- [ ] `python3 .claude/scripts/spectra.py check` is READY
- [ ] Every acceptance criterion has passing evidence in report.md
- [ ] UI check: the built UI matches the mockups (screenshots in `screens/`), or why it was skipped
- [ ] QA pass; code review done with no open Important finding
- [ ] Security review done (high risk) and threat model updated
- [ ] Living documents in `docs/capabilities/` and `docs/architecture/overview.md` updated
- [ ] Decisions and assumptions in report.md reviewed
- [ ] Release notes, deploy steps, rollback steps and monitoring written in report.md
- [ ] No secrets, credentials or debug leftovers

## Deploy and rollback
<!-- Order of steps, migrations, flags, what to watch after deploy, how to roll back. -->
