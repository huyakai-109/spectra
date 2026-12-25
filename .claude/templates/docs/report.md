---
doc: report
source: ai
id: "{{ID}}"
verify: pending          # pending | pass | fail   (engine-owned: python3 .claude/scripts/spectra.py verify --record <id>)
verify_run: ""           # engine-owned: when, where, commit, exit code
qa: pending              # pending | pass | fail   (QA engineer: every criterion verified, exploratory done)
ui_check: n/a            # n/a | pass | fail | skipped  (ux-designer: built UI vs mockups in a browser)
ui_check_reason: ""      # why the UI check was skipped (no browser tool, the app does not start)
review: pending          # pending | done
open_issues: 0           # open Important review findings
security_review: n/a     # n/a | pending | done    (required when risk is high)
accepted: pending        # pending | yes | no      (human only, when [autonomy].merge = "human")
rework: ""               # pending | done  (set by autopilot after the user rejects; the team sets done)
status: open             # open | shipped
pr: ""
merge: ""                # engine-owned: auto when ship enabled auto-merge
---

# Report: {{TITLE}}

## Verification
<!-- One row per acceptance criterion (AC-n), plus the verify command, end-to-end, accessibility, performance and
     security checks. Evidence: test file::name, CI run link, screenshot path or a short output excerpt.
     Result: pass | fail. -->
| Check | Evidence | Result |
|-------|----------|--------|

## QA
<!-- QA engineer: test design used, regression scope, exploratory testing charter and findings,
     defects found (severity, status). -->

## UI check
<!-- ux-designer, after verify, for features with mockups or frontend tasks: the built UI next to the mockup in a
     browser (Playwright MCP); screenshots in screens/. Important = differs from the approved mockup or fails WCAG.
| Screen and state | Mockup | App | Difference | Severity | Status |
|---|---|---|---|---|---|
| List, empty | screens/mockup-list-empty.png | screens/app-list-empty.png | none | - | - |
-->

## Review
<!-- code-reviewer (code), system-architect (architecture), security-reviewer (security), ux-designer (built UI),
     verifier (each acceptance criterion tried in the running app).
     Severity: Important (must fix before merge) | Nit (optional, at most 5). Status: open | fixed | accepted (reason). -->
| # | Reviewer | Severity | Where | Finding | Status |
|---|----------|----------|-------|---------|--------|

## Acceptance
<!-- project-manager (AI): each acceptance example of spec.md and each AC met, with evidence? Definition of Done
     (docs/README.md) met? Is the Goal of spec.md met? -->

## Release
<!-- Version (SemVer) and changelog entry; user-facing release notes; PR title and link (body has "Spectra-Change: {{ID}}");
     deploy steps and order; configuration and flags; rollback steps; what to watch after deploy (dashboards, alerts,
     SLO) and for how long; owner on call. -->

## Decisions and assumptions
<!-- Where spec.md was silent and the AI decided inside its intent: project-manager (business) or system-architect
     (technical). People review these in the pull request.
| When | Question | Decided by | Decision | Why |
|---|---|---|---|---| -->

## Autopilot log
