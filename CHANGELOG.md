# Changelog

## 1.1.0 - 2026-12-23

Closes three gaps against Anthropic's AI-native SDLC playbook. Nothing that 1.0 does changes; every addition is a
new command, a new step or an option whose default keeps 1.0's behaviour.

- **Bug lane** (`spectra new <slug> --bug`, `/spectra-plan --bug`): after the plan is approved, the AI writes a test
  that reproduces the bug and records it with `spectra red <id> --test <file>`; the engine runs verify and requires
  it to fail. The hook then blocks the AI from editing that test until the pull request is open, and delivery checks
  that the test is unchanged. `spectra unlock <id>` (people only) releases it when the test itself is wrong.
  When to use it (a feature that exists works wrong, low risk) and when not is in the README, `guide/usage.md`, a new
  flow diagram (`visualize/assets/flow-bug.svg`) and the simulation.
- **Plan drift:** `spectra check` (locally and in CI) and delivery list files changed outside `tasks.md`; each one
  is named and explained in `report.md` > Decisions and assumptions.
- **Review rules:** `init --ci` adds `REVIEW.md` at the repository root (passes, Important versus Nit, at most 5
  nits, what to skip); the Claude review workflow follows it.
- **`[autonomy].human_review`:** `"none"` (default, auto-merge as before), `"high"` or `"all"`: the pull requests it
  covers open as drafts and wait for a code owner and `spectra accept` instead of auto-merge.
- README built on the AI-native SDLC playbook: its principles, Spectra stage by stage, what Spectra adds, and a
  roadmap measured against the playbook's plays.

## 1.0.0 - 2026-12-23

First public release of Spectra, spec-driven development for Claude Code.

- Four phases per feature (spec, design, plan, build) with people approving after the spec, the design and the plan;
  three ways to run: step by step, automatic with stops, straight through.
- A team of 9 agents, a Python engine (standard library only) and Claude Code hooks that enforce the gates.
- MVP mode: describe the whole app once, approve once, build one feature after another, one pull request each.
- Recorded verification, traceability from acceptance criteria to tests, CI gates and safe auto-merge.
- Living architecture with system design and database diagrams in one drawing style (`spectra draw`).
- Team standards for a layered .NET API and a React frontend.
- A click-through simulation of one feature (`visualize/`, Vietnamese and English).
