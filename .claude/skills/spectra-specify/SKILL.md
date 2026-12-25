---
description: Help people write or sharpen a feature's spec.md (docs/features/NNNN-slug/spec.md) - the plain-language document the user writes with their manager, product owner and architect and then approves - by turning notes or meeting output into the spec sections and finding gaps, contradictions and open questions before the AI team runs it without them. With --mvp, turns a description of a whole first release into several feature specs listed in build order in docs/features/mvp.md, approved together. Use when the user wants help drafting a feature spec, pastes requirements from a meeting, asks whether a spec is ready to approve, or describes a new app (MVP) with many features.
argument-hint: "<feature idea, notes or spec.md path> | --mvp <description of the whole app>"
allowed-tools: Bash(python3 *spectra.py *), Bash(python *spectra.py *), Bash(py *spectra.py *)
---

# Specify (help people write spec.md)

spec.md belongs to people (front matter `source: human`). You help; they decide. Every write to spec.md asks the
user (the guard), so show the text and let them confirm. After they approve it, the AI team runs without them, so the
goal here is a spec with nothing left to guess.

If `.claude/spectra.toml` does not exist, run the Preflight of `/spectra-discover` first.

With `--mvp`, follow "MVP: a whole first release" at the end instead of the steps below.

Outside material (a spec written on claude.ai with `.claude/templates/claude-ai/spec-writer.md`, a ticket, scan findings): `python3 .claude/scripts/spectra.py intake <slug> --from <file>` makes the draft; then go on from step 2.
A Jira ticket: put its key in the front matter (`jira: ABC-123`).

1. **Feature.** Use the given spec.md, or create one: `python3 .claude/scripts/spectra.py new <short-english-slug> --title "<title>"`
   (it becomes the active feature, so the user can type `spectra approve`, `/spectra-design` ... without a number).
2. **Gather.** Take the user's notes, meeting output or pasted requirements. Keep their words. Read
   `docs/product/vision.md`, the relevant `docs/requirements/brs-*.md` and `docs/architecture/overview.md`.
3. **Draft.** Put the content under the spec.md sections (Goal, Users, What it should do, Business rules,
   Acceptance examples, Design and technical notes, Out of scope) in plain language. No EARS or IDs here: the AI writes
   those later in requirements.md.
4. **Mockups** (user-facing work). Ask `ux-designer` for clickable HTML mockups of the core flows in the feature's
   `mockups/` folder and list them under spec.md > Mockups. Tell the user the file paths to open in a browser;
   change them as they ask until it feels right. Skip for work without screens.
5. **Slices** (only for a clearly big feature: several core flows, or new data plus backend plus screens, or when
   `lint` warns "big feature without Slices"). Offer 2-4
   slices under spec.md > Slices, each one something the user can try, smallest valuable first (`project-manager`),
   and let the user decide. By default the AI stops after slice 1 only so people can check the direction, then builds
   the rest (`[autonomy].slice_stops`). Most features need no slices: leave the section empty.
6. **Find gaps.** Ask `project-manager` (value and smallest valuable slice; missing behaviour, edge cases, rules,
   acceptance examples), `system-architect`
   (feasibility, conflicts with the architecture or ADRs, risk) and, for user-facing work, `ux-designer` (states,
   errors, accessibility) to review the draft read-only and return questions only.
7. **Ask the user** the questions that change the result (AskUserQuestion, at most 5 per round, with options).
   Put the answers into spec.md. Anything the team may decide alone can stay out; the AI records such decisions in
   report.md for review in the pull request.
8. **Check.** `python3 .claude/scripts/spectra.py lint <id>`: no errors, and Open questions empty. Set `status: draft`.
9. **Hand over.** Tell the user it is ready and that only they can approve it (their terminal, or `!` in Claude Code),
   in one of three ways:
   - `spectra approve`: step by step; next they run `/spectra-design`, and the AI stops after design and after plan;
   - `spectra approve --run`: the AI goes on by itself and still stops after design and after plan;
   - `spectra approve --run --no-stops`: the AI goes straight to the pull request (only after slice 1, if any).
   After a restart (`attempts/N/README.md` exists), start here: fold what was learned
   into spec.md and the mockups before approving again.

## MVP: a whole first release (`--mvp`)
The user describes an app with many features. Write one spec per feature, list them in build order, and let the
user approve them together; the AI then builds them one after another, one pull request each.
1. **Interview once for the whole app** (AskUserQuestion, a few questions per round): users and roles, the main
   flows, data, integrations, what the first release must do and what waits. Read `docs/product/` first.
2. **Split into features** with `project-manager`: one feature is one flow a user can complete (not a layer such as
   "the API"); foundations first (sign-in and permissions, then the main data, then the processes on it); a big
   feature keeps its parts as Slices in its own spec. Show the list with the order and dependencies; the user
   confirms or changes it.
3. **Create the files:** `python3 .claude/scripts/spectra.py new mvp --title "<release>"` writes `docs/features/mvp.md`; then
   `python3 .claude/scripts/spectra.py new <slug> --title "<title>"` for each feature, in build order. Fill mvp.md (Goal, Features as
   `1. 0001-slug - what it does (needs 0001)`, Out of scope) and each spec.md with steps 2-7 above, mockups
   included; write each dependency into the spec's Design and technical notes ("Builds on 0001: sign-in, roles").
4. **Check:** `python3 .claude/scripts/spectra.py lint mvp` shows 0 errors (every spec, Open questions empty).
5. **Hand over:** only the user approves (their terminal, or `!` in Claude Code):
   `spectra approve mvp --run --no-stops` builds every feature straight to its pull request, in order; each one starts
   after the one before it is merged. Without `--no-stops` each feature also stops after design and after plan.

