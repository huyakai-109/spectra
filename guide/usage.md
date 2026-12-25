# Using Spectra

How to run Spectra on an MVP, a new feature or existing code. Overview: [README](../README.md).

## How to use it: an MVP, a new feature, existing code

| | MVP (new product) | New feature (product exists) | Existing code (legacy) |
|---|---|---|---|
| Before the kit | you build the skeleton | - | build and tests pass on `main` |
| `/spectra-discover` | vision, roadmap, architecture options -> your ADRs | again only when the architecture changes | map the code as it is; write where it differs from the team standard |
| Way to run | all features at once: `/spectra-specify --mvp`, `spectra approve mvp --run --no-stops` | step by step (`spectra approve`, then each phase skill) | step by step, with people merging at first |

### Which skill when
| Skill | Use it for | How often |
|---|---|---|
| `/spectra-discover` | set up the repository: vision, roadmap, architecture, repository-specific rules | once per repository; again after big changes (`/spectra-discover architecture`) |
| `/spectra-specify` | phase 1: write the spec with the agents, with questions and mockups; a spec from claude.ai or findings come in with `spectra intake` | every feature |
| `/spectra-design` | phase 2: requirements.md + design.md, then stop 1 | every feature, step by step |
| `/spectra-plan` | phase 3: tasks.md, then stop 2; `--quick` for a small low-risk change without spec or design; `--bug` for a bug fix | every feature, step by step |
| `/spectra-build` | phase 4: code, verify, QA, review, delivery, pull request | every feature, step by step |
| `/spectra-run` | phases 2-4 on its own, up to the next stop (started by `--run`) | automatic runs, or to resume |
| `/spectra-status` | progress, and what the AI is waiting for | whenever you want |

### Common setup (once per repository)
1. Install the kit and run `init --ci` and `doctor` ([Install in a project](reference.md#install-in-a-project-once)). `init` also
   writes the short command `spectra` (see [Commands](reference.md#commands)).
2. Do the GitHub steps only you can do: a ruleset on the default branch and "Allow auto-merge"
   ([CI and auto-merge](reference.md#ci-and-auto-merge)).
3. Run `/init` in Claude Code: it writes a `CLAUDE.md` at the repository root with the build, test and run commands
   and the folder layout. Cut what the kit already covers (naming, layers, testing style live in `.claude/rules/`);
   keep it to a few dozen lines. Run `/init` again only when the structure changes a lot, not for each feature.
4. Run `/spectra-discover` (below, per path).

### MVP (new product): describe the app once, approve once
1. **Build the skeleton yourself first**: the .NET solution with its four layers, or the Vite + React project, with
   one endpoint or page and one test passing, pushed to `main`. The kit works on a codebase; it does not choose your
   architecture for you. The team standard to follow is in `.claude/rules/` and `.claude/references/`.
2. **Common setup** above (`init` detects the stack from the skeleton).
3. **`/spectra-discover`**:
   - Phase 1: the AI interviews you (a few questions per round) and drafts `docs/product/vision.md`, `roadmap.md`
     and the business rules (`docs/requirements/brs-<domain>.md`). You edit and keep them; they are yours.
   - Phase 2: system-architect proposes 2-3 options for each big choice; you decide, and each decision becomes an
     ADR. The leads write the conventions into `docs/architecture/overview.md`, and the agents draw your system's
     design and database there ([Your system, drawn](#your-system-drawn-system-design-and-database)): check the
     diagrams before the first feature.
4. **Describe the whole app once:** `/spectra-specify --mvp <what the app does, for whom, the main flows>`. The agents
   interview you once for the whole app, split it into features (one flow a user can complete each; foundations
   first: sign-in and permissions, then the main data, then the processes on it) and, once you agree, write:
   ```text
   docs/features/mvp.md               the features in build order, with what each needs
   docs/features/0001-login/          spec.md + mockups
   docs/features/0002-products/       spec.md + mockups
   docs/features/0003-approval/       spec.md + mockups
   ```
5. **Read and approve once:** check mvp.md (the right features, in the right order) and the specs, then
   `spectra approve mvp --run --no-stops`. The kit lists every feature, asks once, approves them all and queues them.
6. **The AI builds them one after another:** 0001 to its pull request, which merges when CI is green; then 0002 on
   top of the merged code; and so on. One pull request per feature, so each one is easy to review or revert.
   `spectra status` shows `MVP queue: 1/3 merged, now 0002-products`. If a feature gets stuck (the spec contradicts
   itself, 3 failed fix rounds), the queue waits there: answer in its `report.md` and run `/spectra-run`.
   Without `--no-stops`, every feature also stops after design and after plan.
7. Two repositories (API and web): build the API feature first, then start the web spec from it with
   `spectra new <slug> --from ../api/docs/features/NNNN-slug` ([React frontend and two repositories](standards.md#react-frontend-and-two-repositories)).
8. **After the MVP**, add features one at a time, step by step (below). Keep *Out of scope* honest: an MVP is mostly
   what you leave out.

![MVP: describe the app, approve once, then a background queue builds each feature to its own merged pull request](visualize/assets/flow-mvp.svg)

### New feature (product exists): step by step
```text
/spectra-specify <paste the meeting notes>   # phase 1: spec.md and mockups with the agents
spectra approve                               # you approve the spec (of the active feature)
/spectra-design                               # phase 2: requirements.md + design.md -> stop 1
spectra approve design                        # product owner checked requirements.md, you checked design.md
/spectra-plan                                 # phase 3: tasks.md -> stop 2
spectra approve plan                          # you checked tasks.md
/spectra-build                                # phase 4: code ... pull request (merges when CI is green)
# then deploy with the runbook in report.md
```
To let the AI go on by itself after an approval, add `--run` to it (`spectra approve design --run`).

| | Step by step | Automatic, with stops | Automatic, straight through |
|---|---|---|---|
| Approve the spec with | `spectra approve` | `spectra approve --run` | `spectra approve --run --no-stops` |
| After design | stop 1; `spectra approve design`, then type `/spectra-plan` | stop 1; `spectra approve design --run` | no stop |
| After plan | stop 2; `spectra approve plan`, then type `/spectra-build` | stop 2; `spectra approve plan --run` | no stop (the policy gate checks the plan) |
| Who runs the phases | you, in Claude Code, watching | the AI in the background (`/spectra-run`, log in `.claude/state/runs/`) | the AI in the background |
| Good for | new features on a product that exists | features where you only check the documents | one feature in one go |

![Automatic with stops: three background runs, one per phase, each ending at the next approval](visualize/assets/flow-auto.svg)

### Existing code (legacy): step by step, people merge at first
1. **Make `verify` trustworthy on `main` first.** `init` writes the build and test command; run it. If tests fail
   today, every run will stop on them: fix them, or narrow `[commands].verify` to what passes and widen it later.
2. **Common setup** above. If the repository already has `.claude/settings.json`, keep it: `init` merges the kit's
   hooks into it.
3. **`/spectra-discover`**:
   - Phase 2 maps the code as it is (an Explore agent reads it first) into `docs/architecture/overview.md`, with
     diagrams of the system and the database as they really are (from the code, the entities and the migrations).
     Review it in the PR: every later feature is built on this description.
   - Each lead writes `.claude/rules/<area>/project.md`: only where this repository does things differently from the
     team standard (for example no test project yet, another folder layout, `Include` used widely). The shared
     standard is never edited for one repository.
   - An existing `docs/` folder: `/spectra-discover migrate-docs` maps it first and moves files only with your
     confirmation.
4. **Run features step by step**, and set `[autonomy].merge = "human"` in `.claude/spectra.toml` until you trust the
   tests: the AI opens a draft PR and people merge (`spectra accept`).
5. **Few tests around the code you will touch?** Make the first spec "tests for <area>": characterisation tests that
   pin today's behaviour. Bug fixes always start with a failing test.
6. **Small fixes** do not need a full spec: `/spectra-plan --quick <change>` (low risk only). **Bugs:**
   `/spectra-plan --bug <the bug>`: the AI first writes a test that fails because of the bug and records it
   (`spectra red`); the hook then locks that test until the pull request is open, so the fix goes into the code.
   If the test itself is wrong, you run `spectra unlock`.
7. **Where the code differs from the standard**, the AI follows the existing code and records the difference in
   `report.md`. It only touches the files its plan names, so a clean-up the spec did not ask for is its own spec.

### Along the way: slices, fixes, questions, changes
- **Slices** (big features): after slice 1 the AI stops so you can try it; `spectra approve slice --run` builds the
  rest. `lint` warns when a big spec has no slices.
- **Fixes:** the lead that owns the file fixes a failure; after 3 rounds the AI stops and calls you.
- **The AI needs you** (the spec contradicts itself, or money, legal or security trade-offs): the question is in
  `report.md`; answer it and run `/spectra-run` (or the phase skill) again.
- **Change of mind:** edit spec.md or the mockups and approve again; the AI updates the documents after it, and the
  stops after the change come back.
- **Wrong direction:** `spectra restart --reason "..."` keeps the attempt in `attempts/N/` and sends the spec back to
  draft.
- **Progress:** `/spectra-status`.

### Bug fix: the bug lane

**Use it when** a feature that already exists works wrong, the cause is likely small, and the risk is low: a wrong
total, a filter that drops rows, a button that does not save. You open it yourself when you find or receive the bug;
the kit does not detect bugs.

**Do not use it** for a new feature or a change of what a feature should do (that is a spec: `/spectra-specify`), or
for a bug in sign-in, permissions, payments, personal data, a migration or infrastructure: those go through
`/spectra-specify` and the full flow, where a bug fix still starts with a failing test but the test is not locked.

**How it runs:**
```text
/spectra-plan --bug Discount applied twice: 100 with a code of 10 shows 80   # tasks.md with how to reproduce
spectra approve plan                                                       # you approve the plan
/spectra-build                                                             # the steps below
```
1. The AI writes a test that reproduces the bug and runs `spectra red --test <file>`. The engine runs verify and
   requires it to **fail**; a test that passes does not show the bug and is refused.
2. From then on the hook blocks the AI from editing that test, by the edit tools or by the shell, until the pull
   request is open. The only way to make it pass is to fix the code.
3. Before delivery the engine checks that the test is unchanged. The pull request waits for people to review and
   accept it, like the quick lane.
4. If the test itself is wrong (it misread the requirement), you check it and run `spectra unlock`.

![The bug lane](visualize/assets/flow-bug.svg)

### UI check: the built UI next to the mockups

**When it runs:** in the build, after verify and before QA, for every feature (not the quick or bug lane) that has
mockups or frontend tasks. You do nothing; `[ui].check = "off"` turns it off.

**What happens:**
1. The UX designer starts the app (`[ui].serve`, opens `[ui].url`) and serves the feature's `mockups/`.
2. With the browser tool (Playwright MCP, set up by `init --stack react` in `.mcp.json`; Claude Code asks you once
   to allow it) it opens every mocked screen and state in both, and saves the pairs of screenshots in the feature's
   `screens/`.
3. It compares layout, fields, buttons, text and states (empty, loading, error) and writes the UI check table in
   `report.md`: Important when the app differs from the approved mockup or fails accessibility, Nit otherwise.
4. Any Important row: `ui_check: fail`; the frontend lead fixes it, verify runs again, the check runs again (at most
   3 rounds, then the AI asks you). None: `ui_check: pass`, on to QA.
5. No browser (CI, no Node) or the app will not start: `ui_check: skipped` with the reason, written in `report.md`
   and the pull request; the feature continues and delivery shows it as a warning.

Other stacks: add `.mcp.json` yourself (copy `.claude/templates/mcp.json`) and set `[ui].serve` and `[ui].url`.

### After the build: pull request, CI and merge

When the code works, the AI does the rest up to the merge; you deploy.

1. **Delivery prep** (AI): acceptance against the spec, release notes, the deploy and rollback runbook in
   `report.md` > Release, the architecture docs if the system changed.
2. **Pull request** (AI): commit on `feat/<NNNN>-<slug>`, push, `gh pr create` with the PR template; the link is saved in
   `report.md`. Without `gh` the AI writes the PR text into `report.md` and stops.
3. **CI on the pull request** (GitHub Actions): `spectra-gate` (documents, evidence, QA, reviews), `verify` (build and
   tests again), the security scans, and the Claude review (`REVIEW.md`; not on drafts).
4. **Merge**, one of two ways (below).
5. **Deploy** to production: always people, with the runbook. The AI never deploys.

**Merged by GitHub or reviewed by you: the kit decides from three things you chose.**

| You choose | Where | When | Default |
|---|---|---|---|
| `[autonomy].merge`: `"auto"` or `"human"` | `.claude/spectra.toml` | once, when you install the kit | `"auto"` |
| `[autonomy].human_review`: `"none"`, `"high"` or `"all"` | `.claude/spectra.toml` | once, when you install the kit | `"none"` |
| the lane: `/spectra-specify` (full) or `/spectra-plan --quick` / `--bug` | the command you type | when you start the work | - |
| `risk: high` (optional) | the front matter of `spec.md` | when you write the spec | empty: the AI rates it |

A pull request **merges by itself** only when all three hold; otherwise it **waits for you**:
1. the full lane (not quick, not bug);
2. `merge = "auto"`;
3. `human_review` does not cover it: `"none"` covers nothing, `"high"` covers features with `risk: high`
   (sign-in, payments, personal data, migrations, infrastructure), `"all"` covers every pull request.

On GitHub you see it at once: a normal pull request merges by itself when the required checks pass; a **draft**
waits for you.

**When the pull request waits for you:**
1. Read the diff and the CI results on GitHub, and the feature's `report.md`: evidence per criterion, QA, UI check,
   reviews, and above all *Decisions and assumptions* (where the AI decided alone).
2. Agree: `spectra accept` (the active feature; or `spectra accept <name>`). The kit checks the evidence again and
   records who accepted and when. Then mark the pull request ready and merge it.
3. Disagree: `spectra accept --reject "reason"`. The next run fixes it on the same branch and pull request and asks
   you again.

**Which settings when:**

| Situation | Set |
|---|---|
| Existing code, or tests you do not trust yet | `merge = "human"`: every pull request waits for you |
| Tests you trust, but money, data or sign-in must pass a person | `merge = "auto"`, `human_review = "high"`, and write `risk: high` in the specs that must |
| A team where a code owner reviews everything | `merge = "auto"`, `human_review = "all"` (CODEOWNERS approve) |
| A new product with good tests, speed first | the defaults: `merge = "auto"`, `human_review = "none"` |

Quick and bug lanes always wait for you, whatever the settings. With an MVP and pull requests that wait for you, the
queue goes on to the next feature after you merge.

For auto-merge, GitHub needs once: **Allow auto-merge**, a ruleset that requires the Spectra checks, and `gh` signed in
([CI and auto-merge](reference.md#ci-and-auto-merge)). Without the ruleset the kit refuses to turn auto-merge on.

### What runs on its own, and how to turn it off

Everything below is on after `spectra init --ci` (and `--stack`). The flow itself does not change. To turn one off,
edit `.claude/spectra.toml` (or delete the workflow file).

| What | What it does | Turn off |
|---|---|---|
| Format and lint after each edit | after the AI edits a matching file, the formatter runs, then lint; lint errors go back to the AI at once | `[format].on_edit = false` |
| Claude fixes red CI | a check fails on a feature PR: Claude reads the logs, fixes the code on the branch, at most 3 rounds, then comments that a person is needed; never touches tests' meaning or workflows | `[ci].fix = false` |
| `@claude` on the PR | write `@claude ...` in a PR comment (people with write access): Claude makes the change on that branch | `[ci].mention = false` |
| Parallel worktrees | leads of different areas build at the same time, each in its own git worktree, then their work is merged | `[autonomy].worktrees = false` |
| Verifier | in the review step, an agent that did not build the feature runs the app and tries every acceptance criterion | `[autonomy].verifier = false` |
| Release by environment | `deploy.yml`: dev after each merge, then staging, then production; people approve staging and production in GitHub (Settings -> Environments -> Required reviewers); production refuses to run unprotected | leave `[deploy].*` empty |
| Weekly audit -> draft spec | `spectra-maintain.yml` runs `[maintain].audit`; findings become a draft spec in a draft PR for you to finish and approve | `[maintain].schedule = false` |
| Guardrail evals | a PR that changes `.claude/` runs `.claude/evals/` with headless Claude Code (no self-approval, no code before the plan, no secrets) | `[evals].on_pr = false` |
| Risk lock | the risk is the highest of `spec.md` (yours) and `requirements.md` (AI): the AI can raise it, never lower it | always on |

The CI parts need the `ANTHROPIC_API_KEY` secret; without it they skip with a notice.

**Other additions you use when you want:**
- `spectra metrics`: first-pass rate (no fix round, no rework), fix rounds, hours from approval to merge, hours per
  stop. From the documents only. For company-wide usage and cost, use the OpenTelemetry file in
  `.claude/templates/managed/`.
- **Specs from people without Claude Code:** they write on claude.ai in a Project with the instructions in
  `.claude/templates/claude-ai/spec-writer.md`; you bring the file in with `spectra intake <name> --from spec.md`,
  then approve as usual. `intake` also takes scan findings, an alert or a ticket text: it keeps them under Source
  material of a new draft spec.
- **Jira:** write the ticket key in `spec.md` (`jira: ABC-123`); the AI starts the PR title and each commit with it,
  so Jira links them by itself. `[jira]` and `spectra init --jira` (Atlassian MCP) are prepared for letting the AI
  read and update tickets later; keys go in environment variables, never in a file.
- **Company rules:** `.claude/templates/managed/` has a managed-settings template and where each OS keeps it.

### Tips for good results
1. **Spend the time in `/spectra-specify`.** The spec decides almost everything: answer the agents' questions fully,
   give concrete acceptance examples, and say what is out of scope.
2. **Always mock up screens.** Changing a mockup is far cheaper than changing code.
3. **Slice big features.** `lint` warns when a big spec has no slices.
4. **Read the documents at the stops, not only the code at the end.** A wrong API or data model found at stop 1
   costs minutes; found in the PR it costs the whole build.
5. **Keep the architecture description current** (`/spectra-discover architecture` after big changes): every agent
   reads it.

## Your system, drawn: system design and database

The kit does not ship a design: once it is in your repository, the agents draw the design of **your** product, from
your spec and your code. In a repository for a badminton court booking app, for example:

| When | Where | What the agents draw | Who |
|---|---|---|---|
| `/spectra-discover` (once) | `docs/architecture/overview.md` | **context**: players, the court owner, the payment gateway, SMS; **containers**: web, API, database, the job that releases unpaid bookings; **runtime**: booking a slot and paying, with the error when the slot is taken; **deployment**; **data model**: an ER diagram of `COURT`, `TIME_SLOT`, `BOOKING`, `PAYMENT`, `USER` | system-architect; backend-lead the data model |
| every feature, phase 2 | the feature's `design.md` | what this feature changes: for "Book a court", the tables and columns it adds (`BOOKING`, `PAYMENT`, a unique key on court + slot) as an ER diagram, and a sequence diagram of the booking flow | backend-lead (database), system-architect (the rest) |
| delivery | `overview.md` | the diagrams updated to the system as built after the feature | system-architect, backend-lead |

- **One drawing style, any system.** `.claude/references/architecture/diagrams.md` fixes how the diagrams look, never what is in
  them: the agents draw only the components your repository really has. The container diagram uses the kit's own
  renderer: white rounded boxes on a grid with a line icon, coloured by role (blue for people, clients, databases and
  external systems; green for services, gateways and workers; red for caches and queues), straight or right-angled
  lines that never cross a box, arrows labelled `Save payment [SQL]` and coloured by kind, a dashed system
  boundary. [An example of the style](visualize/assets/example-containers.svg) (a court booking app, only to show the look).
- **Where the drawings live:** the container diagram is a short text spec in a `spectra-draw` block of the `.md`;
  `spectra draw` renders it to an SVG next to the document, which GitHub shows as a picture. The ER and sequence
  diagrams are Mermaid, which GitHub draws itself. Either way the pull request shows a change line by line.
- For existing code the diagrams describe what the code really does (entities, migrations, configuration), not what
  it should do.
- At **stop 1** a developer reads the feature's diagrams in `design.md` instead of the migration; mistakes in the
  data model are cheapest to fix there.
- `spectra lint` warns when `overview.md` lacks one of the five diagrams (write "N/A" where one does not apply, such as no
  database), when `design.md` changes the database without an ER diagram, and when a drawing is missing, out of
  date (run `spectra draw`) or has an arrow through a box.

## When the AI decides and when it stops

When the spec leaves a small detail open, project-manager (business) or system-architect (technical) decides in the
spirit of the spec and writes it under `report.md` > *Decisions and assumptions*. You read it at the next stop or in
the PR.

**Besides stops 1 and 2, the AI stops to ask you only when:**
- the spec has slices: after slice 1, for you to try (default);
- the spec contradicts itself, a business rule or an ADR;
- something the team cannot decide alone is missing: money, legal, security trade-offs, a new external service;
- a fix fails after 3 rounds;
- 3 turns in a row make no progress;
- the main branch is not set up for auto-merge.

The question and the reason are in `report.md`. Answer, then run `/spectra-run` (or the phase skill) again.

## Large features: mockups, slices, restart

Going straight through suits small features and an MVP. For large ones it pays to see the result early and correct
course early. The kit supports three things, all optional:

**1. Mockup before approval.** In `/spectra-specify`, ux-designer builds a clickable HTML mockup of the main flows in
`docs/features/NNNN-slug/mockups/`. You open it in a browser and ask for changes until it is right. The mockup is part
of the spec: approving the spec approves the mockup, frontend-lead builds to it, and QA and ux-designer compare the
build with it. Changing the mockup after approval needs a new approval.

**2. Build in slices.** List the order under *Slices* in spec.md (each slice is something you can try). The AI plans
the whole feature but builds only slice 1, verifies, runs QA and review, opens a draft PR, then stops so you can check
the direction. Later slices run without stopping (`[autonomy].slice_stops = "first"`; use `"each"` to look after every
slice, `"none"` to never stop). Most features do not need slices. A spec without slices but with more than 8
acceptance examples or 3 or more mockups gets a lint warning (also shown by `approve`): a big feature built in one go
is the case this section is about. Leave it if one go is what you want; the limits are
`[autonomy].slice_hint_examples` and `slice_hint_mockups` (0 turns the warning off).

```bash
spectra approve 1 slice --run     # slice 1 is right: the AI builds the remaining slices
# or edit spec.md / the mockup, then: spectra approve 1 --run   # change direction: the AI updates requirements, design, tasks
```

After the last slice it continues as usual: the PR is ready and merges itself when CI is green.

**3. Start over** when it has gone too far off course:

```bash
spectra restart 1 --reason "wrong data model: orders and payments must be separate"
```

This moves requirements, design, tasks and report to `attempts/1/` with the reason, closes the PR (keeping the branch
for reference) and sets spec.md back to draft. You write the lesson into the spec (`/spectra-specify` helps), then
`approve 1 --run`. The new run reads `attempts/` first so it does not repeat what failed.

Only people can run `approve ... slice` and `restart`: the hook blocks them when the AI tries.

