---
doc: tasks
source: ai
id: "{{ID}}"
title: {{TITLE}}
lane: {{LANE}}
risk: {{RISK}}
status: todo
created: {{DATE}}
---

# Tasks: {{TITLE}}

<!-- HOW, against the real code. Another engineer could build it from this file alone.
     Check: python3 .claude/scripts/spectra.py lint {{ID}}
     Approval unlocks code edits. By default a person approves it at stop 2: spectra approve plan. A feature approved
     with --no-stops is approved by the policy gate (python3 .claude/scripts/spectra.py gate <id>) when lint is clean and the
     Plan review has no open Important finding. It also covers requirements.md, design.md and contracts/. Ticking
     boxes keeps it. -->

## Context
<!-- Full lane: "Implements requirements.md and design.md", the key design points and the contract version.
     Quick lane: the request in the user's words; 1-3 criteria as "- AC-1: Given ..., when ..., then ...";
     why the change is small and safe (risk low, no auth, payments, personal data, migrations or infrastructure). -->

## Tasks
<!-- Small (about an hour), ordered, contract first. One area per task; its owner builds it:
     backend -> backend-lead, frontend -> frontend-lead, infra -> devops-engineer, qa -> qa-engineer.
     Autopilot runs tasks of different areas in parallel when their files do not overlap; a task with
     "Depends on" waits for those tasks. When spec.md has Slices, every task names its slice ("Slice: 2"):
     the AI builds one slice, then stops for people to look at it.
- [ ] T1: Add the order contract test and endpoint skeleton
  - Area: backend
  - Slice: 1
  - Files: `src/orders/api.py` (new), `tests/orders/test_api.py` (new)
  - Test first: `tests/orders/test_api.py::test_create_order_returns_201` fails before the change
  - Done when: the test passes and verify is green
- [ ] T2: Show the order form states against the contract (mocked API)
  - Area: frontend
  - Files: `web/orders/OrderForm.tsx` (new), `web/orders/OrderForm.test.tsx` (new)
  - Depends on: T1
  - Test first: `OrderForm.test.tsx` "shows the problem detail for a 422" fails before the change
  - Done when: all states in the UX section render and verify is green -->

## Test plan
<!-- Every acceptance criterion maps to at least one automated test at the right level of the test strategy
     (unit, integration, contract, end-to-end). The QA engineer adds the test design technique (equivalence
     partitions, boundary values, decision table, state transition), negative cases and non-functional checks
     (performance budget, accessibility, security). -->
| Acceptance criterion | Test (file :: name) | Level | Technique / notes |
|----------------------|---------------------|-------|-------------------|

## Verify
```bash
# exact commands; the default is [commands].verify in .claude/spectra.toml
```

## Release and operations
<!-- DevOps engineer. Environments touched; configuration and secrets (names only, never values); feature flag;
     migration order (expand -> migrate -> contract); deploy strategy (rolling, blue-green, canary); observability
     (logs, metrics, traces, alerts, dashboards); SLO and error-budget impact; post-deploy checks.
     Quick lane: "N/A" if nothing changes in operations. -->

## Risks and rollback
<!-- Risks with mitigations; a concrete rollback (revert, flag off, down-migration or forward fix), how we know it is
     needed (signal, threshold) and who decides. -->

## Plan review
<!-- system-architect: does the plan follow design.md, the contract, the ADRs and the architecture? Verdict and findings.
     High risk: security-reviewer too. Format: - [Important|Nit] <finding> - open | fixed
     Autopilot's policy gate needs this section filled and no open Important finding. -->
