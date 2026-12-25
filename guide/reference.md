# Spectra reference

Installation, configuration and every command. Overview: [README](../README.md).

## What the kit contains

Only `.claude/` is copied into the project root; `init` creates `docs/` from `.claude/templates/docs/`:

```text
spectra/
├── .claude/                     → copy to <project>/.claude/
│   ├── CLAUDE.md                working rules Claude reads every session
│   ├── settings.json            hooks (guardrail + Stop hook) and permissions
│   ├── spectra.toml             kit configuration: verify command, code areas, autonomy level
│   ├── agents/                  10 agents (table below)
│   ├── evals/                   guardrail eval cases (spectra eval)
│   ├── skills/spectra-*/        /spectra-specify, /spectra-design, /spectra-plan, /spectra-build, /spectra-run, /spectra-discover, /spectra-status
│   ├── rules/                   short standards, loaded only when the AI edits a file matching `paths:`
│   │   ├── spectra-docs.md      how documents in docs/ are written
│   │   ├── backend/             architecture.md, coding-standards.md, testing.md
│   │   └── frontend/            react.md, data.md, testing.md
│   ├── references/              longer guides, read by agents when needed
│   │   ├── writing-specs.md     requirements, acceptance criteria, NFRs, spec delta
│   │   ├── review-checklist.md  review checklist against the team's backend standard
│   │   ├── architecture/        diagrams.md: the drawing style of the system design diagrams
│   │   ├── backend/             feature-flow.md, api-contract.md, excel-import-export.md, deployment.md
│   │   └── frontend/            feature-flow.md, react.md, sign-in.md
│   ├── templates/               document templates (docs/), CI workflows, PR template, CODEOWNERS,
│   │                            rule template for /spectra-discover, .editorconfig for .NET (dotnet/),
│   │                            managed settings (managed/), spec writer for claude.ai (claude-ai/), .mcp.json
│   └── scripts/                 spectra.py (engine), spectra_draw.py (draws the container diagrams), spectra-hook.sh
├── guide/                       for people using the kit (no need to copy):
│   ├── usage.md, reference.md (this page), standards.md
│   └── visualize/               click-through simulation of one feature (open index.html in a browser), and assets/:
│                                the README diagrams (gen-flows.py draws them) and an example of the drawing style
└── tests/                       only for developing the kit (no need to copy)
```

At run time the engine keeps its state in `.claude/state/` (added to `.gitignore` automatically).

**The 10 agents:**

| Agent | Model | Does |
|---|---|---|
| project-manager | opus | PM, PO and BA in one: finds gaps in the spec, writes `requirements.md`, decides what the spec leaves open, checks acceptance, updates the living spec, release notes |
| ux-designer | sonnet | HTML mockups, the UX part (flows, states, copy), compares the build with the mockup, WCAG 2.2 AA |
| system-architect | opus | `design.md` (contract, threat model, diagrams), plan and architecture review, `architecture/overview.md` with the system design diagrams, proposes ADRs |
| backend-lead | sonnet | the database design in `design.md` (tables, migrations, ER diagram) and the data model in `overview.md`; backend tasks: API, business logic, migrations; tests first |
| frontend-lead | sonnet | frontend tasks: React screens from the mockup, client generated from OpenAPI; tests first |
| devops-engineer | sonnet | CI/CD, image, configuration, secrets, monitoring, deploy and rollback runbook |
| qa-engineer | sonnet | test plan for every acceptance criterion, adds missing tests, decides `qa: pass/fail` |
| code-reviewer | sonnet | read-only: reviews the diff against the spec, the plan and the team standard |
| security-reviewer | opus | read-only: threat model (STRIDE), security review; required for high risk |
| verifier | sonnet | did not build it: runs the app and tries every acceptance criterion as a user; changes no code |

## Install in a project (once)

```bash
cp -r spectra/.claude /path/to/project/                  # Windows: copy the .claude folder with Explorer
cd /path/to/project
python3 .claude/scripts/spectra.py init --name "Product name" --ci
python3 .claude/scripts/spectra.py doctor                    # checks that everything works
```

`init` also writes the short command `spectra` (`spectra` and `spectra.cmd` next to `.claude/`): from then on `./spectra doctor`
in Git Bash, `.\spectra doctor` in PowerShell ([Commands](#commands)).

- `init` detects whether the repository is .NET (has `*.sln`/`*.csproj`) or React (has a `package.json` using
  `react` and `vite`). For a new repository without code, add `--stack dotnet` or `--stack react`. Other stacks:
  `--set "commands.verify=<lint + test command>"`.
- `--ci` adds GitHub Actions workflows, a PR template and CODEOWNERS (see [CI and auto-merge](#ci-and-auto-merge)).
- If the project already has its own `.claude/settings.json`, do not overwrite it: copy the rest and run `init`,
  which merges the kit's hooks and permissions into your settings.
- Windows: use `py -3` instead of `python3`. Hooks run through Git Bash (`sh`) and find Python 3.9+ on their own.

`init` fills the empty values in `.claude/spectra.toml` (values you already set are kept):

| | .NET (ASP.NET Core Web API, EF Core) | React (Vite, TypeScript) |
|---|---|---|
| `[commands].verify` | `dotnet build`, `dotnet test` | `npm run lint`, `typecheck`, `test -- --run`, `build` |
| `[areas]` | backend: `*.Server/**`, `*.BusinessLogic/**`, `*.Repositories/**`, `*.DataAccess/**`, `*.Common/**`...; infra: `**/Dockerfile`, `docker-compose*.yml`... | frontend: `src/**`, `e2e/**`, `openapi/**`...; infra: `**/Dockerfile`, `nginx/**`... |
| CI (`--ci`) | `setup-dotnet` + `dotnet restore`; set `dotnet-version` in `spectra-check.yml` to match the project | `setup-node` 24 + `npm ci` |
| Rules loaded automatically | `rules/backend/` when editing `*.cs`, `*.csproj` | `rules/frontend/` when editing `*.ts`, `*.tsx` |

Then open Claude Code in the project and run `/spectra-discover`. The AI describes the current architecture in
`docs/architecture/overview.md`, writes what is specific to the repository into `rules/<area>/project.md`, and can help
you draft the vision and roadmap. For a repository with an existing `docs/` folder, use `/spectra-discover migrate-docs`.

## The `docs/` folder

You do not copy or create it. `spectra init` makes the skeleton from `.claude/templates/docs/`, and each step of
the work adds its own files:

| Folder / file | What it is | Written by | Created when |
|---|---|---|---|
| `README.md` | map of the documents | AI | `init` |
| `product/vision.md`, `product/roadmap.md` | product direction | people | `init` (template); `/spectra-discover` drafts them with you |
| `requirements/brs-<domain>.md` | business rules, processes, non-functional requirements, data and compliance | people | `/spectra-discover` (the folder: `init`) |
| `ux/` (optional) | UI/UX design when there is a designer | people | by hand, when you have one |
| `features/NNNN-name/spec.md` | **the only input you approve** | people | `/spectra-specify`, `spectra new` or `spectra intake` |
| `features/NNNN-name/mockups/` | HTML mockups of the main flows, approved with the spec | people (ux-designer drafts) | `/spectra-specify` |
| `features/NNNN-name/requirements.md`, `design.md` | what the AI derives from the spec | AI | `/spectra-design` |
| `features/NNNN-name/tasks.md` | the plan | AI | `/spectra-plan` |
| `features/NNNN-name/report.md`, `screens/` | evidence, decisions, UI check screenshots | AI | `/spectra-build` |
| `features/NNNN-name/attempts/N/` | discarded attempts (`restart`), with the reason | engine | `spectra restart` |
| `architecture/overview.md` | the current architecture | AI, reviewed by people in the PR | `init` (template); `/spectra-discover` fills it; each build updates it |
| `architecture/decisions/` | ADRs | people decide, the AI only proposes | the folder: `init`; an ADR when the architect proposes one |
| `capabilities/` | what the system does today | AI | the folder: `init`; a file per capability at delivery |
| `operations/` | runbooks, SLOs | AI drafts, people review | `init` (README); runbooks at delivery |

Deleted a skeleton file by mistake? Run `spectra init` again: it adds what is missing and never overwrites a file
that exists.

Each file's front matter says `source: human` or `source: ai`. The hook **blocks the AI from editing people's
documents** unless you confirm. In a background run nobody is there to confirm, so it cannot edit them.

## Risk and security

Every feature has a risk: you can set it in `spec.md` (`risk: high`), and project-manager rates it in `requirements.md`.
The highest of the two counts, so the AI can raise the risk you set but never lower it:

| Risk | Also required |
|---|---|
| low | nothing |
| medium | the *Security and privacy* section of `design.md` (threat model); the engine reminds the leads to add feasibility notes |
| high | as medium, plus a STRIDE table, and security-reviewer reviews both the plan and the code |

STRIDE asks six questions of every entry point: spoofing, tampering, repudiation, information disclosure, denial of
service, elevation of privilege. The engine blocks a high-risk spec without this table. When a spec rated `low`
mentions a word from `[security].high_risk_keywords` (login, permission, payment, upload, migration...), the engine
warns you to check the rating.

## CI and auto-merge

`init --ci` adds to `.github/`:

| File | Does |
|---|---|
| `workflows/spectra-check.yml` | job `spectra-gate` (`spectra.py check`: the feature in the PR has the documents, tests and reviews it needs to merge) and job `verify` (the project's verify command) |
| `workflows/security.yml` | jobs `secrets`, `sast`, `dependency-review` on PRs; `sbom` on push |
| `workflows/claude-review.yml` | Claude comments a review on the PR, never approves. Needs the `ANTHROPIC_API_KEY` secret; delete the file if not wanted |
| `workflows/claude-ci-fix.yml` | a red check on a feature PR: Claude fixes it on the branch, at most `[ci].fix_rounds`, then asks a person |
| `workflows/claude-mention.yml` | `@claude ...` in a PR comment by someone with write access: Claude makes the change |
| `workflows/deploy.yml` | dev, staging, production with GitHub Environments; commands in `[deploy]`; production refuses to run without a protection rule |
| `workflows/spectra-maintain.yml` | weekly `[maintain].audit`; findings become a draft spec in a draft PR |
| `workflows/spectra-evals.yml` | guardrail evals when a PR changes `.claude/` |
| `pull_request_template.md`, `CODEOWNERS` | PR template; a person must approve changes to `docs/` |
| `REVIEW.md` (repository root) | what the Claude review checks, Important versus Nit, at most 5 nits, what to skip; edit it to tune the review |

Safe auto-merge (required):
1. GitHub → Settings → enable **Allow auto-merge**.
2. A ruleset for the main branch:
   - require a pull request;
   - required checks: `spectra-check / spectra-gate`, `spectra-check / verify`, `security / secrets`, `security / sast`,
     `security / dependency-review`;
   - block force pushes.
3. Install `gh` (GitHub CLI) and run `gh auth login`.

`ship` **refuses to enable auto-merge** when the main branch does not require the Spectra checks. If the ruleset requires a
person's approval, the PR waits for that person. To have people merge, set `merge = "human"` in `.claude/spectra.toml`.
Which pull requests merge by themselves and which wait for you, and which settings to use when: [After the build](usage.md#after-the-build-pull-request-ci-and-merge).

## Configuration: `.claude/spectra.toml`

| To change... | Edit |
|---|---|
| auto-merge or people merge; fix rounds; background command | `[autonomy]`: `merge`, `max_fix_rounds`, `stall_limit`, `run_command` |
| where to stop when the spec has slices | `[autonomy].slice_stops`: `"first"` (default), `"each"`, `"none"` |
| when a spec without slices gets the "big feature" warning | `[autonomy].slice_hint_examples` (8), `slice_hint_mockups` (3); 0 = off |
| where a run waits for people after the spec | `[autonomy].stops`: `["design", "plan"]` (default), `["plan"]`, `[]`; `approve --no-stops` skips both for one feature |
| no background runs, always both stops | `[autonomy].mode = "supervised"` |
| features run without the plan stop: high risk still waits for you | `[autonomy].max_auto_risk = "medium"` |
| the UI check after verify (built UI vs mockups in a browser) | `[ui].check`: `"auto"` (features with mockups or frontend tasks) or `"off"`; `[ui].serve` starts the app, `[ui].url` is where it opens |
| which pull requests wait for a code owner although `merge = "auto"` | `[autonomy].human_review`: `"none"` (default), `"high"` (high risk), `"all"` |
| format and lint after each AI edit | `[format]`: `on_edit`, `command`, `lint`, `files` (`{file}` = the edited file) |
| CI fixes and `@claude` | `[ci]`: `fix`, `fix_rounds`, `mention` |
| deploy commands per environment | `[deploy]`: `dev`, `staging`, `production` |
| weekly audit, evals | `[maintain]`: `schedule`, `audit`; `[evals]`: `on_pr`, `timeout` |
| parallel worktrees, verifier | `[autonomy].worktrees`, `[autonomy].verifier` |
| Jira (prepared) | `[jira]`: `site`, `project`, `email_env`, `token_env`; `init --jira` adds the Atlassian MCP |
| stack, language, verify command | `[project].stack`, `[language]`, `[commands]` |
| how strictly code edits are blocked without an approved plan; how strictly documents are checked | `[gates]`: `code`, `bash_writes` (`enforce`/`ask`/`off`), `lint` (`error`/`warn`/`off`) |
| words that force a risk re-check | `[security].high_risk_keywords` |
| secrets, protected branches, permissions per role, folders per lead | `[guard]`, `[roles]`, `[areas]` |

## Commands

### In Claude Code
| Command | Use when |
|---|---|
| `/init` | once per repository, after the skeleton exists: writes the root `CLAUDE.md` (built into Claude Code) |
| `/spectra-discover` | first setup, architecture description, moving an old `docs/` (`migrate-docs`) |
| `/spectra-specify` | phase 1: write spec.md with the agents (questions, mockups); `--mvp` for a whole first release |
| `/spectra-design` | phase 2: requirements.md + design.md, then stop 1 |
| `/spectra-plan` | phase 3: tasks.md, then stop 2; `/spectra-plan --quick <change>` for a small change; `/spectra-plan --bug <the bug>` for a bug fix that starts with a locked failing test |
| `/spectra-build` | phase 4: code, verify, QA, review, delivery, pull request |
| `/spectra-run` | phases 2-4 on their own up to the next stop (`spectra approve ... --run` starts it); resume a run; the MVP queue |
| `/spectra-status` | progress, what the AI is waiting for, whether the guardrails run |

### In the terminal: `spectra <command>`
`init` writes a short command next to `.claude/`. Run it from the repository root:

| Shell | Type |
|---|---|
| Git Bash, macOS, Linux | `./spectra approve 1` |
| PowerShell | `.\spectra approve 1` |
| Command Prompt (cmd) | `spectra approve 1` |
| any (long form) | `python3 .claude/scripts/spectra.py approve 1` (Windows: `py -3` instead of `python3`) |

Below, `spectra` stands for the form of your shell. Without a feature, a command uses the active one (`*` in
`spectra status`); add a name or number (`product-approval`, `3`) for another. Every command has
`--help`. Commands marked **people only** are blocked by the hook when the AI tries them.

**Setup (once per repository)**
```bash
python3 .claude/scripts/spectra.py init --name "Product name" --ci   # first time, long form: config, docs/, hooks, the spectra command; --ci adds the GitHub workflows
spectra init --stack react                                           # empty repository: say the stack (dotnet | react)
spectra init --set "commands.verify=npm run lint && npm test -- --run"   # change one setting
spectra doctor                                                       # check the installation, hooks, CI and CODEOWNERS
spectra init --jira                                                  # add the Atlassian MCP (Jira) to .mcp.json
spectra metrics [--json]                                             # first-pass rate, fix rounds, hours to merge
spectra intake <name> --from spec.md                                 # a spec written on claude.ai, findings, an alert -> draft spec
spectra eval [--list|--case <name>]                                  # run the guardrail evals
```

**Each feature**
```bash
spectra new login --title "Email login"            # creates docs/features/0001-login/spec.md (/spectra-specify does this for you)
spectra new login-ui --from ../api/docs/features/0007-login   # start from the API repository's spec
spectra lint                                       # are the specs ready? errors block approval, warnings do not
spectra draw [--check]                             # render the spectra-draw diagrams in docs/ to SVG (--check: only report)
spectra approve                                    # people only: approve the spec; step by step, next /spectra-design
spectra approve --run                              # people only: approve, the AI goes on by itself to stop 1
spectra approve --run --no-stops                   # people only: approve, the AI goes straight to the pull request
spectra approve design [--run]                     # people only: stop 1 passed (requirements.md + design.md)
spectra approve plan [--run]                       # people only: stop 2 passed (tasks.md)
spectra approve slice --run                        # people only: slice 1 is right, build the remaining slices
spectra approve product-approval design            # the same for another feature, by name (or number: 3)
spectra restart --reason "wrong data model"        # people only: drop the attempt, spec back to draft
```

**A bug fix**
```bash
spectra new discount-total --bug --title "Discount applied twice"   # /spectra-plan --bug does this for you
spectra approve plan                                                # people only: the plan for the fix
spectra red --test tests/test_total.py                              # used by the AI: verify must fail; the test is locked
spectra unlock                                                      # people only: the test itself is wrong
```

**An MVP (several features at once)**
```bash
spectra new mvp --title "First release"            # creates docs/features/mvp.md (/spectra-specify --mvp does this for you)
spectra lint mvp                                   # every spec listed in mvp.md is ready
spectra approve mvp --run --no-stops               # people only: approve all, build them in order, one PR each
spectra queue status                               # which features are merged, which one is being built
```

**Following a run**
```bash
spectra autopilot status                           # which feature runs and which step it is on
spectra status --all                               # every feature, its phase and the next step
spectra next                                       # what happens next for the active feature, and why
spectra trace                                      # each acceptance criterion -> requirement, test, evidence
spectra autopilot stop                             # stop the run; resume later with /spectra-run
```
Background runs (`--run`) start `claude -p "/spectra-run 1" --permission-mode auto` and write their logs to
`.claude/state/runs/`. When the AI stops for you, the question is in the feature's `report.md`: answer it, then run
`/spectra-run` (or the phase skill) again.

**People merging** (`[autonomy].merge = "human"`)
```bash
spectra accept                                     # people only: accept the delivered feature
spectra accept --reject "totals are wrong for refunds"     # people only: send it back
```

**Used by the AI and CI (you do not need to run them):** `verify --record <id>` (runs the verify command and records
the result), `gate <id>` (policy gate, for features without the plan stop), `check <id>` (ready for review or merge;
CI runs it on every PR), `synced <id>` (documents updated after a spec change), `slice-next <id>`, `ship <id>` (marks
the PR ready and turns on auto-merge), `autopilot start|block <id>`, `queue next|wait` (the MVP queue), `config <section.key>` (read by the workflows), `add`, `capability`, `use`, `hook`.

