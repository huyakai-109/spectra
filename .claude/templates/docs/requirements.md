---
doc: requirements
source: ai
id: "{{ID}}"
title: {{TITLE}}
status: todo              # the AI sets draft when the file is complete
risk: {{RISK}}            # low | medium | high  (AI classifies; medium: threat model; high: STRIDE + security review)
capabilities: []          # living specs this feature touches, e.g. [auth, billing] -> docs/capabilities/<name>.md
created: {{DATE}}
---

# Requirements: {{TITLE}}

<!-- Written by the AI (project-manager, ux-designer) FROM spec.md, which people wrote and approved. Every
     requirement traces back to a section of spec.md. Where spec.md is silent, decide inside its intent and record
     the assumption in report.md > Decisions and assumptions; where it contradicts itself, stop and ask.
     Headings, IDs (FR-, NFR-, BR-, AC-) and Given/When/Then stay in English. Check: python3 .claude/scripts/spectra.py lint {{ID}} -->

## Source
<!-- spec.md (approved by ... on ...), docs/requirements/brs-*.md and ADRs this feature relies on. -->

## Business need
<!-- Business requirement (BABOK): the outcome that justifies this change and how we will know it worked (a metric). -->

## Stakeholders and users
<!-- Who is affected and how; the primary user of this change. -->

## Requirements
### User stories
<!-- - As a <role>, I want <capability>, so that <benefit>. -->
### Functional
<!-- EARS, one behaviour each:
- FR-1: When <trigger>, the system shall <response>.
- FR-2: While <state>, the system shall <response>.
- FR-3: If <unwanted condition>, then the system shall <response>. -->
### Non-functional
<!-- ISO/IEC 25010 characteristic + measurable target, e.g.
- NFR-1: Performance efficiency: p95 latency of POST /orders is below 300 ms at 50 requests per second.
- NFR-2: Interaction capability: the flow meets WCAG 2.2 AA. -->

## Business rules
<!-- - BR-1: stated once, referenced by id elsewhere (domain rules live in docs/requirements/brs-<domain>.md). -->

## Acceptance criteria
<!-- One observable outcome each; cover happy path, validation errors, permissions, empty and limit values,
     dependency failure. Every FR is referenced by at least one criterion.
- [ ] AC-1 (FR-1): Given <context>, when <action>, then <observable outcome>. -->

## UX
<!-- UX Designer: flows, screens and every state (empty, loading, partial, error, success, disabled), copy,
     accessibility (WCAG 2.2 AA), responsive behaviour; follow the designs linked in spec.md and docs/ux/ if present. "N/A" if nobody sees the change. -->

## Spec delta
<!-- For each capability in the front matter: what changes in docs/capabilities/<capability>.md (OpenSpec style).
### <capability>
- ADDED: Requirement <name>: The system shall ...
- MODIFIED: Requirement <name>: ... (was: ...)
- REMOVED: Requirement <name> (reason) -->

## Transition requirements
<!-- Data migration or backfill, feature flag, rollout, training, user communication. "N/A" if none. -->

## Out of scope
<!-- What this change deliberately does not do (from spec.md "Out of scope"). -->

## Traceability
| spec.md section / example | Requirement | Acceptance criterion |
|---------------------------|-------------|----------------------|

