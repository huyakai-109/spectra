# Changelog

## 1.3.0 - 2026-12-25

Closes the remaining plays of the AI-native SDLC playbook. The flow (phases, stops, ways to run, MVP) does not change;
every addition is on by default and has a switch in `.claude/spectra.toml` (`guide/usage.md`, "New in 1.3").

- **Format and lint after each edit:** a PostToolUse hook runs `[format].command` and `[format].lint` on the file the
  AI edited; lint errors go back to the AI at once. `init --stack` fills them (prettier + eslint, dotnet format).
- **CI:** `claude-ci-fix.yml` (Claude fixes a red check on the feature branch, at most `[ci].fix_rounds`, then asks a
  person), `claude-mention.yml` (`@claude` on a pull request), `deploy.yml` (dev, staging, production with GitHub
  Environments; production refuses to run unprotected), `spectra-maintain.yml` (weekly audit -> draft spec),
  `spectra-evals.yml`. `init --ci` puts the stack's toolchain into each of them.
- **Parallel worktrees and a verifier:** the build action names `isolation: worktree` when several areas build at
  once; a 10th agent, `verifier`, runs the app against every criterion in the review step.
- **Risk lock:** the risk is the highest of spec.md, requirements.md and tasks.md, so the AI can raise the risk people
  set but not lower it.
- **New commands:** `spectra metrics`, `spectra intake`, `spectra eval`, `spectra config`, `init --jira`.
- **Guardrail evals** in `.claude/evals/`: no self-approval, no code before the plan, no secrets.
- **Templates:** managed settings with OpenTelemetry (`templates/managed/`), a spec writer for claude.ai Projects
  (`templates/claude-ai/`).
- **Jira:** `jira:` in spec.md goes into commits and the PR title; `[jira]` prepared for reading and updating tickets.
- Fix rounds are written to the Autopilot log (metrics count them).
- `doctor` checks that all four Spectra hooks are installed, lists optional workflows that are missing and,
  for React, whether the browser tool for the UI check is set up. Old references to README sections now point to
  `guide/reference.md`.
- Leaner repository: the root `docs/` folder is gone (`init` creates it from `.claude/templates/docs/`, so only
  `.claude/` is copied into a project); the README is shorter, details live in `guide/`.

## 1.2.0 - 2026-12-24

Adds one step to the build; nothing that 1.1 does changes for features without mockups or frontend tasks.

- **UI check** (`ui-check`, after verify and before QA, for features with mockups or frontend tasks): the UX
  designer starts the app, opens every mocked screen and state in the mockup and in the app with the browser tool
  (Playwright MCP), saves both screenshots in the feature's `screens/` and writes the UI check table in `report.md`.
  `ui_check: fail` (an Important difference) is fixed like failed QA; no browser or no app gives `ui_check: skipped`
  with `ui_check_reason`, shown in the pull request and as a delivery warning.
- `[ui]` in `spectra.toml`: `check = "auto" | "off"`, `serve`, `url`. `init --stack react` fills them
  (`npm run dev`, `http://localhost:5173`) and adds `.mcp.json` with Playwright MCP (headless, isolated profile).
- `.mcp.json` is a protected path: the AI asks you before it adds or changes a tool there.
- The pull request template asks for the UI check.
- `visualize/` moved into `guide/visualize/`: the repository root keeps `.claude/` (the kit), `docs/` (the skeleton
  to copy), `guide/` (for people) and `tests/`.
- Docs: "After the build: pull request, CI and merge" in `guide/usage.md`: what happens after the code works, which
  pull requests merge by themselves and which wait for you, who sets what and when, and which settings to use when.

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
