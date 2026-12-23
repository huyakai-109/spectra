## Workflow: Spectra 1.1 (spec-driven development)

<!-- Claude Code reads .claude/CLAUDE.md as project instructions. If the project already has a CLAUDE.md at its
     root, both are loaded. -->

- People write and approve `docs/features/NNNN-slug/spec.md`; then the AI team runs it to a merged PR
  in four phases: spec (`/spectra-specify`) -> design (`/spectra-design`, stop 1) -> plan (`/spectra-plan`, stop 2) -> build
  (`/spectra-build`). `/spectra-run <id>` (started by `spectra approve <id> ... --run`) runs the phases up to the next stop;
  `--no-stops` skips stops 1 and 2. One slice at a time when spec.md lists Slices. An MVP is several features
  listed in `docs/features/mvp.md`, approved together (`spectra approve mvp`) and built one after another, one PR each.
- Map of `docs/`: `docs/README.md`. Front matter `source: human` = written by people: read it, change it only with the
  user's confirmation. `source: ai` = yours to keep current.
- Trace every requirement to spec.md. Where spec.md is silent, decide inside its intent and record it in
  report.md > Decisions and assumptions; where it contradicts itself, stop and ask.
- Edit source code only when the feature's tasks.md is approved.
- People approve (`spectra approve [spec|design|plan|mvp]`); never run it, never write approval or acceptance fields.
- Record verification only with `python3 .claude/scripts/spectra.py verify --record <id>`; merge only through `python3 .claude/scripts/spectra.py ship <id>`.
- Start every bug fix with a failing test; never weaken, skip or delete tests.
- Build to the contract in design.md; report a Deviation instead of changing it silently.
- Never commit secrets, push to protected branches or deploy to production.
- Area rules load by path from `.claude/rules/`; worked examples live in `.claude/references/`.
- Diagrams of the system (overview.md, design.md) follow `.claude/references/architecture/diagrams.md`: its drawing style, the
  system's own content; after changing an `spectra-draw` block run `python3 .claude/scripts/spectra.py draw`.
- On Windows without `python3`, run the same commands with `python` or `py -3`.

### Known pitfalls
<!-- Add one line when Claude makes the same mistake twice. -->
