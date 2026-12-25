# Spectra

**A spec-driven development framework for Claude Code, built on Anthropic's AI-native SDLC playbook.**

People decide *what* to build and approve it as a spec. A team of ten AI agents designs, plans, builds, tests and
reviews it, and delivers a pull request with the evidence attached. The engine enforces every gate in between, so
the process holds whether or not the model remembers it.

![version](https://img.shields.io/badge/version-1.3.0-blue) ![license](https://img.shields.io/badge/license-MIT-green)
![Claude Code](https://img.shields.io/badge/Claude%20Code-skills%20%2B%20agents%20%2B%20hooks-8A2BE2)

## Why Spectra

Coding agents can write a feature in minutes. What still costs teams time is everything around the code: agreeing on
what to build, keeping the agent inside that agreement, and trusting what comes out. Spectra addresses this by
combining a method with an operating model:

- **Spec-driven development** supplies the method: an approved specification is the single source of truth, and
  every artifact downstream of it must trace back to it.
- **Anthropic's AI-native SDLC playbook** supplies the operating model: how a lifecycle runs when agents do the work
  and people govern it at defined gates.

The name says the same thing: **Spec** + **tra**ce. Everything the AI produces (requirements, design, tasks, code,
tests) traces back to a section of a spec that a person approved, and the kit verifies that it does.

## Foundation 1: spec-driven development

In spec-driven development the specification, not the code, is the primary artifact: it is written and agreed first,
it drives every step that follows, and the result is judged against it. Spectra turns each of these principles into a
rule the engine and the hooks enforce:

| Principle | Enforced in Spectra by |
|---|---|
| The spec precedes the code | no work starts until a person approves `spec.md`; source code stays locked until the plan is approved |
| The spec is the source of truth | every requirement, acceptance criterion and task cites a section of the spec; gaps are decided within its intent and recorded, contradictions stop the run |
| Intent is separated from implementation | `spec.md` states *what* (people) → `requirements.md` and `design.md` state *how* → `tasks.md` states the steps |
| Results are verified against the spec | each acceptance criterion maps to a test and recorded evidence (`spectra trace`); CI blocks a merge when any link is missing |
| Changes flow from the spec | an amended spec is re-approved; the derived documents are regenerated and their approval gates reopen |
| The spec stays current | after each delivery, capability specs and the architecture description are updated to match the running system |

Spectra is **spec-anchored**: the spec governs a feature for its whole life and stays linked to the code, while the
code itself is still authored and edited rather than regenerated from the spec. Whether an implementation means what
its spec means is established by tests, QA, independent review and the verifier; the engine guarantees the
structure, not the semantics.

## Foundation 2: the AI-native SDLC playbook

[The AI-native SDLC playbook](https://claude.com/resources/articles/the-ai-native-sdlc-playbook) (Anthropic, 2026)
argues that while agents made writing code fast, planning, review and release still move at human speed, so the
lifecycle itself must be redesigned around agents, with people accountable at explicit gates. Spectra adopts its
principles as design rules:

| Playbook principle | Spectra's implementation |
|---|---|
| People remain accountable by reviewing artifacts at gates | people approve the spec, the design (stop 1) and the plan (stop 2); approvals are commands only a person can run |
| Each stage commits an artifact the next stage consumes | `spec.md` → `requirements.md` + `design.md` → `tasks.md` → code, tests and `report.md`, all versioned in git |
| Controls move from manual checks into configuration | hooks lock code before the plan, block self-approval and protect people's documents; CI and the branch ruleset gate the merge |
| The agent that wrote the code does not approve it | reviews run in separate read-only agents, plus a verifier that never saw the build |
| Git history is the audit trail | every decision, approval and recorded result is a file reviewed in a pull request |

And it covers every stage of the playbook's lifecycle:

| Stage | Spectra |
|---|---|
| 1. Plan | `/spectra-specify`: the spec is written with the agents (questions, clickable mockups) and approved with `spectra approve` |
| 2. Design | `/spectra-design`: requirements with acceptance criteria traced to the spec; a contract-first design with the data model and a threat model; **stop 1** |
| 3. Build | `/spectra-plan`, **stop 2**, `/spectra-build`: area leads build test-first in parallel worktrees, with formatting and linting after every edit |
| 4. Test | the engine runs and records the tests; QA checks every criterion; the UI is compared with the mockups in a browser; independent reviews and a verifier; at most three fix rounds |
| 5. Deploy | a pull request behind CI gates; Claude fixes failing checks and responds to `@claude`; auto-merge only behind required checks; release by environment, with people approving staging and production |
| 6. Maintain | a scheduled audit turns findings into a draft spec for people to approve |

The playbook's `intent.md`, `spec.md` and `plan.md` correspond to Spectra's `spec.md`, `requirements.md` +
`design.md`, and `tasks.md`. Spectra is an independent project; it is not affiliated with or endorsed by Anthropic.

## What Spectra adds

- **An engine that runs the lifecycle.** `spectra.py` reads the documents and recorded results, decides each next
  step and refuses to move on when a gate is not met, so the order does not depend on the model following instructions.
- **Recorded verification and traceability.** The engine runs the tests itself; every acceptance criterion traces to
  a requirement, a test and its evidence (`spectra trace`).
- **Ten agents:** project manager, UX designer, system architect, backend lead, frontend lead, DevOps engineer, QA
  engineer, code reviewer, security reviewer, verifier.
- **Risk levels** that decide the reviews; the AI can raise the risk people set, never lower it.
- **Three ways to run** the same gates, an **MVP mode** (a whole first release approved once, one pull request per
  feature), **slices** for large features, and a **bug lane** whose failing test the AI may not change.
- **Living architecture:** your system and database drawn in one style, kept current after each feature.
- **Team standards** for a layered .NET API and a React frontend, loaded only when the AI edits a matching file.

## One feature: four phases, three approvals

| Phase | You type | The agents produce | To go on |
|---|---|---|---|
| 1. Spec | `/spectra-specify` | `spec.md` and mockups, with you | `spectra approve` |
| 2. Design | `/spectra-design` | `requirements.md`, `design.md` (API, database, permissions, threat model) | **stop 1**: `spectra approve design` |
| 3. Plan | `/spectra-plan` | `tasks.md`: tasks by area, a test for every criterion | **stop 2**: `spectra approve plan` |
| 4. Build | `/spectra-build` | code, tests, recorded results, reviews, runbook, pull request | GitHub merges it, or you review it; people deploy |

Three ways to run, with the same stops:

| | Step by step | Automatic, with stops | Straight through |
|---|---|---|---|
| Approve with | `spectra approve` | `spectra approve --run` | `spectra approve --run --no-stops` |
| Who starts the next phase | you type it | the AI, in the background | the AI, with no stop after design or plan |

Commands work on the feature you are on, so you never type a number. Which pull requests merge by themselves and
which wait for you, the MVP, the bug lane and more: [guide/usage.md](guide/usage.md).

![Step by step: spec, approve, then /spectra-design, stop 1, /spectra-plan, stop 2, /spectra-build, pull request, deploy](guide/visualize/assets/flow-step.svg)

## Quick start

You need Claude Code, Python 3.9+ and git, and GitHub with Actions and the GitHub CLI (`gh`) for the pull requests.

```bash
cp -r spectra/.claude /path/to/project/
cd /path/to/project
python3 .claude/scripts/spectra.py init --name "Product name" --ci    # Windows: py -3
./spectra doctor                                                     # PowerShell: .\spectra doctor
```

`init` creates `docs/` ([what goes in it, and when](guide/reference.md#the-docs-folder)), the CI workflows and the short
command `spectra`. Then, in Claude Code: `/spectra-discover`
once, and for each feature `/spectra-specify` followed by `spectra approve`.

Everything that runs on its own (CI fixes, `@claude`, the verifier, the weekly audit...) is on by default; each has a
switch in `.claude/spectra.toml` ([list](guide/usage.md#what-runs-on-its-own-and-how-to-turn-it-off)).

To click through one feature, open `guide/visualize/index.html` in a browser (Vietnamese and English).

## Documentation

| Read | For |
|---|---|
| [guide/usage.md](guide/usage.md) | an MVP, a new feature, existing code; the bug lane; the UI check; pull requests and merging; what runs on its own; when the AI stops |
| [guide/reference.md](guide/reference.md) | what the kit contains, installation, `docs/`, risk and security, CI, configuration, every command |
| [guide/standards.md](guide/standards.md) | the .NET backend and React frontend standards, an API and a web app in two repositories |
| [CHANGELOG.md](CHANGELOG.md) | what changed in each version |

## Limits

- The result is only as good as the spec.
- Reviews are done by AI; a person should still look at high-risk pull requests.
- The hook reads shell commands heuristically; it is not a sandbox. The real gate is CI plus the branch ruleset.
- The backend standard comes from one reference architecture; another one needs its own `rules/backend/project.md`.

## Developing Spectra

```bash
python -m unittest discover -s tests      # 105 tests
```

Released under the [MIT License](LICENSE).
