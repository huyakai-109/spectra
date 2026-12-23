# Changelog

## Unreleased

- README built on Anthropic's AI-native SDLC playbook: the playbook's principles, Spectra stage by stage,
  what Spectra adds, and a roadmap measured against the playbook's plays.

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
