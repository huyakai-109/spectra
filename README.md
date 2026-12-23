# Spectra

**Spec-driven development for Claude Code: you write and approve the spec, a team of 9 AI agents turns it into a
tested, reviewed pull request, and stops where people need to look.**

![version](https://img.shields.io/badge/version-1.0.0-blue) ![license](https://img.shields.io/badge/license-MIT-green)
![Claude Code](https://img.shields.io/badge/Claude%20Code-skills%20%2B%20agents%20%2B%20hooks-8A2BE2)

The name is **Spec** + **tra**ce: everything the AI produces (requirements, design, tasks, code, tests) traces back to
a section of a spec that a person approved, and the kit checks that it does.

## Why

Coding agents write code fast, but a team needs more than code: questions about what the spec leaves out, an API
agreed before the frontend starts, a test for every acceptance criterion, documents that stay current, and a stop
before any decision only a person should take. Asking for all of that in every prompt does not scale, and a prompt
is only a request. Spectra puts the process into the repository:
- **People decide, the AI does the work.** People write and approve the spec at fixed points; between them the AI
  team works on its own.
- **The rules are enforced, not requested.** A Claude Code hook blocks code edits until the plan is approved and
  blocks the AI from approving its own work; the engine runs the build and tests itself, so no agent can claim a
  result.
- **Everything is written down** in `docs/` (spec, requirements, design, plan, report with evidence and decisions)
  and reviewed in pull requests like code.

## What it does

- **Four phases per feature: spec → design → plan → build**, with a person approving after the spec, after the
  design and after the plan. Run them step by step, let the AI go on by itself between approvals, or go straight
  through for an MVP.
- **A team of 9 agents** with clear roles: project manager, UX designer, system architect, backend lead, frontend
  lead, DevOps engineer, QA engineer, code reviewer, security reviewer.
- **Requirements you can test:** acceptance criteria in Given/When/Then, each traced to the spec and to the tests
  that prove it (`spectra trace`).
- **Contract first:** the API is designed and approved before code; the frontend builds against it.
- **Test-first build:** the leads code in parallel by area, tests first; QA checks every criterion; code and security
  review; up to 3 fix rounds, then the AI stops and asks.
- **A pull request with auto-merge** when every required check passes on GitHub. Deploying to production stays with
  people, with a runbook the AI writes.
- **Living architecture:** `docs/architecture/overview.md` describes the system as built, with diagrams of the
  system and the database in one drawing style, kept current after each feature.
- **An MVP in one go:** describe the whole app once, approve once, and the AI builds the features one after another,
  one pull request each.
- **Team standards included:** rules for a layered .NET API and a React frontend, loaded only when the AI edits a
  matching file.

## How it works

| Part | What it is | Where |
|---|---|---|
| Skills | the phases you type in Claude Code: `/spectra-specify`, `/spectra-design`, `/spectra-plan`, `/spectra-build`, `/spectra-run` | `.claude/skills/` |
| Agents | the 9 roles, each with its own instructions and model | `.claude/agents/` |
| Engine | a Python script (standard library only) that knows each feature's state, decides the next step, lints the documents, runs and records verification, and keeps the MVP queue | `.claude/scripts/spectra.py` |
| Hooks | run before every tool call in Claude Code: block code edits without an approved plan, block the AI from approving, protect secrets and people's documents | `.claude/settings.json` |
| Documents | the spec and everything derived from it, with front matter saying who wrote each file | `docs/` |
| CI | GitHub Actions: the documents gate, the verify command, secret and code scanning; the ruleset decides what may merge | `.github/` (`init --ci`) |

The AI never decides alone whether a phase is done: the engine reads the documents and the recorded results and
says what comes next, and the hook makes sure the AI cannot skip it.

## One feature: four phases, three approvals

| Phase | Skill | Agents | Result | Who checks | To go on |
|---|---|---|---|---|---|
| 1. Spec | `/spectra-specify` | project-manager, system-architect, ux-designer ask you questions; ux-designer makes the mockups | `spec.md`, `mockups/` | you (with the product owner) | `spectra approve` |
| 2. Design | `/spectra-design` | project-manager, ux-designer; system-architect; backend-lead (database) | `requirements.md` (acceptance criteria), `design.md` (API, database changes with an ER diagram, migrations, permissions, threat model) | product owner: requirements; developer: design | **stop 1**: `spectra approve design` |
| 3. Plan | `/spectra-plan` | backend-lead, frontend-lead, devops-engineer; qa-engineer; system-architect reviews | `tasks.md`: tasks by area, order, a test for every criterion | developer | **stop 2**: `spectra approve plan` |
| 4. Build | `/spectra-build` | the leads (in parallel, tests first); qa-engineer; code-reviewer, security-reviewer; project-manager, devops-engineer | code, tests, recorded verification, QA, reviews, release notes, runbook, PR with auto-merge | developer: the PR | deploy with the runbook |

Approving the spec is always required: nothing starts before a person approves it, and the hook blocks the AI from
approving anything itself. The engine (`spectra.py`) decides each next step, keeps code edits locked until the plan is
approved, and runs the build and tests itself, so no agent can claim a result.

### Three ways to run
The stops are the same; what differs is who starts the next phase.

| | Step by step | Automatic, with stops | Automatic, straight through |
|---|---|---|---|
| Approve the spec with | `spectra approve` | `spectra approve --run` | `spectra approve --run --no-stops` |
| After design | stop 1; `spectra approve design`, then type `/spectra-plan` | stop 1; `spectra approve design --run` | no stop |
| After plan | stop 2; `spectra approve plan`, then type `/spectra-build` | stop 2; `spectra approve plan --run` | no stop (the policy gate checks the plan) |
| Who runs the phases | you, in Claude Code, watching | the AI in the background (`/spectra-run`) | the AI in the background (`/spectra-run`) |
| Good for | new features on a product that exists | features where you only want to check the documents | one feature in one go; for a whole MVP: `spectra approve mvp --run --no-stops` |

**No number needed.** Commands work on the **active feature**: the one you are writing or building (marked `*` in
`spectra status`). To name another, add its name or number: `spectra approve product-approval design`,
`/spectra-design 3`. Every approval prints the feature it approves and asks before it writes.

**Step by step** (a new feature): you type each phase skill and approve at the two stops.

![Step by step: spec, approve, then /spectra-design, stop 1, /spectra-plan, stop 2, /spectra-build, pull request, deploy](visualize/assets/flow-step.svg)

**Automatic, with stops:** every approval with `--run` starts Claude Code in the background (`claude -p "/spectra-run 1"`,
no window). `/spectra-run` does the next phase's work, with the same agents as the phase skill, and ends at the next
stop. Progress: `/spectra-status`; log: `.claude/state/runs/`.

![Automatic with stops: three background runs, one per phase, each ending at the next approval](visualize/assets/flow-auto.svg)

**MVP:** the whole app described once (`/spectra-specify --mvp`), approved once, built one feature after another, one
pull request each; the next feature starts after the merge.

![MVP: describe the app, approve once, then a background queue builds each feature to its own merged pull request](visualize/assets/flow-mvp.svg)

## Your system, drawn

Once Spectra is in your repository, the agents describe **your** system in `docs/architecture/overview.md`: context,
containers, the main flows, deployment and the database, and each feature's `design.md` shows what it changes. The
diagrams follow one drawing style ([example](visualize/assets/example-containers.svg)); what they show always comes
from your code. Details: [guide/usage.md](guide/usage.md#your-system-drawn-system-design-and-database).

## Built on

Spectra does not invent a method. It wires known engineering practices into one flow and makes the AI follow them.

| Practice | Used for |
|---|---|
| Spec-driven development | the spec is the source of truth; requirements, design and tasks are derived from it |
| Stage-gate process (Robert G. Cooper) | phases with a gate between them where a person decides go or stop |
| EARS (Alistair Mavin) and Given/When/Then | requirements and acceptance criteria that can be tested |
| arc42 (Gernot Starke, Peter Hruschka) and the C4 model (Simon Brown) | the architecture description and its diagrams |
| Architecture Decision Records (Michael Nygard), MADR format | decisions people take, which the AI only proposes |
| ISO/IEC 25010, ISO/IEC/IEEE 42010 | quality goals, and architecture described per stakeholder concern |
| Test-driven development (Kent Beck) | tests first; every bug fix starts with a failing test |
| STRIDE threat modelling | the security section of a design, required for high-risk features |
| Contract-first APIs (OpenAPI) | the contract between the API and the frontend |
| Expand → migrate → contract | database changes that never break the running version |
| Twelve-factor app, OpenTelemetry, SLSA, SBOM | configuration, observability and supply chain in the team standard |
| Trunk-based development and DORA metrics | short-lived branches, one pull request per feature, small changes |
| WCAG 2.2 AA and Core Web Vitals | accessibility and performance targets for the frontend |

## Related work

Spectra belongs to the same movement as these, and borrows from them. It is not affiliated with any of them.

- **AI-native SDLC.** Anthropic's *AI-native SDLC playbook* describes a lifecycle where intent, specs, plans, code
  and evidence pass between people and agents, with people concentrating their attention at the gates. Spectra
  implements the plan, design, build and test stages of that idea inside Claude Code; deployment and operations stay
  with people.
- **AI-DLC (AWS).** In AWS's AI-Driven Development Lifecycle the AI proposes a plan and asks questions, the team
  approves it, then the AI implements and the team verifies. Spectra follows the same loop and adds enforcement: the
  approval is checked by the engine and the hook, not only asked for.
- **Kiro and GitHub Spec Kit.** Kiro (AWS) splits a spec into `requirements.md` in EARS, `design.md` and `tasks.md`;
  Spec Kit (GitHub) brings spec-driven development to several coding agents. Spectra uses the same three documents,
  with a short human-written `spec.md` in front of them, and adds a team of agents, hard gates, recorded
  verification and CI.

## Requirements

- Claude Code
- Python 3.9 or newer (no packages) and git
- GitHub with Actions; the GitHub CLI (`gh`) for auto-merge and the MVP queue
- For the built-in team standards: .NET (ASP.NET Core, EF Core) or React (Vite, TypeScript). Other stacks work with
  your own verify command and rules.

## Quick start

```bash
cp -r spectra/.claude spectra/docs /path/to/project/
cd /path/to/project
python3 .claude/scripts/spectra.py init --name "Product name" --ci    # Windows: py -3
./spectra doctor                                                     # PowerShell: .\spectra doctor
```

Then, in Claude Code: `/spectra-discover` once, and for each feature `/spectra-specify` followed by
`spectra approve`. The rest of this page explains each step.

To click through one feature step by step, open `visualize/index.html` in a browser (Vietnamese and English: the
VI / EN switch at the top, or `?lang=en`).

## Documentation

| Guide | Read it for |
|---|---|
| [guide/usage.md](guide/usage.md) | using Spectra on an MVP, a new feature or existing code; which skill when; tips; large features (mockups, slices, restart); when the AI stops; the system and database diagrams |
| [guide/reference.md](guide/reference.md) | what the kit contains, installation, the `docs/` folder, risk and security, CI and auto-merge, configuration, every command |
| [guide/standards.md](guide/standards.md) | the team's .NET backend standard, the React frontend standard, and working with an API and a web app in two repositories |

## Limits
- The result is only as good as the spec. Write what matters into the spec.
- Reviews are done by the AI. CI runs the tests again, but a person should still look at high-risk PRs.
- The hook parses shell commands heuristically; it is not a sandbox. The real gate is CI plus the ruleset.
- The backend standard comes from one reference repository. A repository with a different architecture (not the four
  layers above) needs its own `rules/backend/project.md`.

## Developing Spectra

```bash
python -m unittest discover -s tests      # 82 tests
```

Released under the [MIT License](LICENSE).
