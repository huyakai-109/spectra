# Spectra

**Anthropic's AI-native SDLC playbook, built into Claude Code: you write and approve the spec, a team of 9 AI agents
turns it into a tested, reviewed pull request, and stops at the gates where people decide.**

![version](https://img.shields.io/badge/version-1.2.0-blue) ![license](https://img.shields.io/badge/license-MIT-green)
![Claude Code](https://img.shields.io/badge/Claude%20Code-skills%20%2B%20agents%20%2B%20hooks-8A2BE2)

The name is **Spec** + **tra**ce: everything the AI produces (requirements, design, tasks, code, tests) traces back to
a section of a spec that a person approved, and the kit checks that it does.

## The foundation: the AI-native SDLC playbook

Spectra starts from one source: [The AI-native SDLC playbook](https://claude.com/resources/articles/the-ai-native-sdlc-playbook)
(Anthropic, 2026). Its argument: coding agents made writing code fast, while planning, review and release still move
at human speed, so the whole lifecycle has to be redesigned around agents, with people approving at defined gates.
Spectra takes the playbook's principles as its rules:

| Playbook principle | How Spectra applies it |
|---|---|
| People stay accountable; their work moves from doing each step to reviewing artifacts at gates | people write and approve the spec, then approve the design and the plan; the AI does the rest |
| Every stage commits an artifact that the next stage reads | `spec.md` → `requirements.md` + `design.md` → `tasks.md` → code, tests and `report.md`, all in git |
| Controls move from manual review into configuration and hooks | a hook blocks code edits until the plan is approved, blocks the AI from approving its own work and protects people's documents |
| The agent that wrote the code does not approve it | reviews run in separate read-only agents; approvals are people-only commands |
| Git history is the audit trail | every artifact, decision and recorded verification is a versioned file reviewed in pull requests |

Spectra is an independent project built on the playbook's ideas; it is not affiliated with or endorsed by Anthropic.

## From the playbook to Spectra, stage by stage

The playbook names the artifacts `intent.md`, `spec.md` and `plan.md`. In Spectra the person-written `spec.md` plays
the part of the intent, `requirements.md` + `design.md` the part of the playbook's spec, and `tasks.md` the plan.

| Stage | The playbook | Spectra | Status |
|---|---|---|---|
| 1. Plan | intent written with Claude, approved by the product owner | `/spectra-specify`: the spec written with the agents (questions, mockups), approved with `spectra approve`; vision, roadmap and business rules from `/spectra-discover` | done |
| 2. Design | requirements and design in one session, guided by the organisation's skills; concerns flagged | `/spectra-design`: requirements in EARS with acceptance criteria traced to the spec, a contract-first design with the database and a threat model; **stop 1** | done |
| 3. Build | nothing built without an accepted plan; `CLAUDE.md`, skills, hooks, subagents | `/spectra-plan` then **stop 2**; `/spectra-build`: area leads build test-first in parallel, a hook keeps code locked until the plan is approved | done |
| 4. Test | the agent verifies its own work; failing test first for fixes; a fresh-context verifier | the engine runs and records the verify command; QA checks every acceptance criterion; read-only code, architecture and security reviews; up to 3 fix rounds | done |
| 5. Deploy | layered agentic review, agents write only through pull requests, production gated by a release authorisation | review workflow and security scans in CI; `ship` turns on auto-merge only when the ruleset requires the checks; production deployment stays with people, with the runbook the AI writes | partly |
| 6. Maintain | a headless loop that turns production findings into the next intent | runbooks and SLOs drafted in `docs/operations/` | planned |

## What Spectra adds to the playbook

- **An engine that runs the lifecycle.** `spectra.py` reads the documents and recorded results, decides each next
  step (`spectra next`) and refuses to move on when a gate is not met, so the order of the stages does not depend
  on the model following instructions.
- **Recorded verification.** The engine runs the build and the tests itself; no agent can report a result it did
  not get.
- **Traceability.** Every acceptance criterion traces to a requirement, a test and its evidence (`spectra trace`).
- **A team of 9 agents** with clear roles: project manager, UX designer, system architect, backend lead, frontend
  lead, DevOps engineer, QA engineer, code reviewer, security reviewer.
- **Risk levels.** Medium risk needs a threat model, high risk a STRIDE table and a security review; sensitive words
  in a low-risk spec trigger a re-check.
- **Three ways to run** the same gates: step by step, automatic between approvals, or straight through, plus an
  **MVP mode** that approves a whole first release once and builds it feature by feature, one pull request each.
- **Large features:** clickable mockups approved with the spec, slices with a stop after the first, and restart.
- **A bug lane** (`/spectra-plan --bug`): the fix starts with a test that fails because of the bug, and the hook
  locks that test so the AI fixes the code instead of the test.
- **Living architecture:** the system and its database described and drawn in one style, kept current after each
  feature (`spectra draw`).
- **Team standards** for a layered .NET API and a React frontend, loaded only when the AI edits a matching file.

## Roadmap: the rest of the playbook

**Added in 1.1:** a bug lane whose failing test is locked from the AI (*give Claude a feedback loop*); a warning for
files changed outside `tasks.md` (*plan mode as default*); a `REVIEW.md` for the review workflow and
`[autonomy].human_review` so code owners review the pull requests you choose (*AI in the PR review loop*).

**Added in 1.2:** a UI check: after verify, the UX designer opens the built app and the mockups in a browser
(Playwright MCP), saves the screenshots in the feature's `screens/` and lists the differences; important ones are
fixed like failed QA (*give Claude a way to see its work*).

Measured against the playbook's plays, in the order Spectra will close the rest:

| Next | Play |
|---|---|
| `@claude` comments on a pull request fixed by the agent | AI in the PR review loop |
| fix failing CI checks after the pull request opens, until it is green | AI in the PR review loop |
| parallel leads in separate git worktrees; a verifier agent that runs the app | Parallel sessions and subagents |
| `spectra metrics`: first-pass merge rate, approval-to-merge time, fix rounds, wait time at each gate | every stage |
| release authorisation per environment (dev, staging, production) instead of a blanket production block | Hooks as approval gates; CI/CD |
| an eval suite of real tasks that runs whenever `CLAUDE.md`, a skill or a hook changes | Continuous evals in CI |
| a managed-settings template for organisations | Managed settings |
| Maintain: scheduled scans and alerts turned into a draft spec for people to approve | Closing the loop |

## How it works

| Part | What it is | Where |
|---|---|---|
| Skills | the phases you type in Claude Code: `/spectra-specify`, `/spectra-design`, `/spectra-plan`, `/spectra-build`, `/spectra-run` | `.claude/skills/` |
| Agents | the 9 roles, each with its own instructions and model | `.claude/agents/` |
| Engine | a Python script (standard library only) that knows each feature's state, decides the next step, lints the documents, runs and records verification, and keeps the MVP queue | `.claude/scripts/spectra.py` |
| Hooks | run before every tool call in Claude Code: block code edits without an approved plan, block the AI from approving, protect secrets and people's documents | `.claude/settings.json` |
| Documents | the spec and everything derived from it, with front matter saying who wrote each file | `docs/` |
| CI | GitHub Actions: the documents gate, the verify command, secret and code scanning; the ruleset decides what may merge | `.github/` (`init --ci`) |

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

**After the build:** the AI opens the pull request; GitHub merges it when the checks pass, or it opens as a draft and waits for you (quick and bug lanes, `merge = "human"`, `[autonomy].human_review`). Which and when: [guide/usage.md](guide/usage.md#after-the-build-pull-request-ci-and-merge). People always deploy.

**No number needed.** Commands work on the **active feature**: the one you are writing or building (marked `*` in
`spectra status`). To name another, add its name or number: `spectra approve product-approval design`,
`/spectra-design 3`. Every approval prints the feature it approves and asks before it writes.

**Step by step** (a new feature): you type each phase skill and approve at the two stops.

![Step by step: spec, approve, then /spectra-design, stop 1, /spectra-plan, stop 2, /spectra-build, pull request, deploy](guide/visualize/assets/flow-step.svg)

**Automatic, with stops:** every approval with `--run` starts Claude Code in the background (`claude -p "/spectra-run 1"`,
no window). `/spectra-run` does the next phase's work, with the same agents as the phase skill, and ends at the next
stop. Progress: `/spectra-status`; log: `.claude/state/runs/`.

![Automatic with stops: three background runs, one per phase, each ending at the next approval](guide/visualize/assets/flow-auto.svg)

**MVP:** the whole app described once (`/spectra-specify --mvp`), approved once, built one feature after another, one
pull request each; the next feature starts after the merge.

![MVP: describe the app, approve once, then a background queue builds each feature to its own merged pull request](guide/visualize/assets/flow-mvp.svg)

**Bug fix:** when a feature that exists works wrong, use the bug lane, `/spectra-plan --bug <what is wrong>`. You
choose it; nothing detects bugs on its own. The AI first writes a test that fails because of the bug, the hook locks
that test, and the fix has to go into the code. Only for low-risk bugs: a bug in sign-in, permissions, payments,
data or a migration, or a change of what the feature should do, goes through `/spectra-specify` like a feature.
Details: [guide/usage.md](guide/usage.md#bug-fix-the-bug-lane).

![Bug fix: describe the bug, approve the plan, a failing test first that the hook locks, then the fix, then the pull request](guide/visualize/assets/flow-bug.svg)

## Your system, drawn

Once Spectra is in your repository, the agents describe **your** system in `docs/architecture/overview.md`: context,
containers, the main flows, deployment and the database, and each feature's `design.md` shows what it changes. The
diagrams follow one drawing style ([example](guide/visualize/assets/example-containers.svg)); what they show always comes
from your code. Details: [guide/usage.md](guide/usage.md#your-system-drawn-system-design-and-database).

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

To click through one feature step by step, open `guide/visualize/index.html` in a browser (Vietnamese and English: the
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
python -m unittest discover -s tests      # 96 tests
```

Released under the [MIT License](LICENSE).
