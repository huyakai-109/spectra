---
paths:
  - "docs/features/**/*.md"
  - "docs/product/**/*.md"
  - "docs/requirements/**/*.md"
  - "docs/architecture/**/*.md"
  - "docs/capabilities/**/*.md"
---
# Spectra documents (docs/)

- `source: human` files (spec.md, product/, requirements/, ux/, accepted ADRs) are written by people: read them, never edit them without the user's confirmation.
- Trace every FR to a section or example of spec.md (Traceability table in requirements.md).
- Where spec.md is silent, decide inside its intent and record it in report.md > Decisions and assumptions; where it contradicts itself, stop and ask.
- Keep headings, IDs (FR-, NFR-, BR-, AC-, T) and Given/When/Then in English; write content in the docs language of `.claude/spectra.toml`.
- Never write `status: approved`, `approved_*`, `accepted*`, `verify:`, `verify_run:`, `merge:`, `slice:` or `spec_update:`; the engine and the user own them.
- Write FRs in EARS form: `- FR-1: When <trigger>, the system shall <response>.`
- Give every FR a criterion: `- [ ] AC-1 (FR-1): Given <context>, when <action>, then <outcome>.`
- Give every NFR a characteristic and a number: `- NFR-1: Performance efficiency: p95 < 300 ms at 50 rps.`
- Write tasks as `- [ ] T1: ...` with `Area:` (backend, frontend, infra, qa), `Files:`, optional `Depends on:`, `Test first:`, `Done when:`.
- Set `status: draft` on requirements.md and design.md when they are complete.
- Changing requirements.md, design.md or contracts/ after tasks.md is approved reopens the gate; ticking task boxes is free.
- Run `python3 .claude/scripts/spectra.py lint <id>` after editing a feature.
- More examples: `.claude/references/writing-specs.md`.
