---
doc: design
source: ai
id: "{{ID}}"
title: {{TITLE}}
status: todo              # the AI sets draft when the file is complete
created: {{DATE}}
---

# Design: {{TITLE}}

<!-- Written by the AI (system-architect; the affected leads add feasibility notes; security-reviewer reviews high
     risk) FROM spec.md and docs/architecture/. Machine-readable contracts may live in contracts/ next to this file.
     This file, requirements.md and contracts/ are covered by the tasks.md approval: changing them reopens the gate.
     Check: python3 .claude/scripts/spectra.py lint {{ID}} -->

## Approach and components
<!-- Components touched and how the change fits docs/architecture/overview.md and the ADRs in docs/architecture/decisions/.
     Add a Mermaid diagram when the feature adds or changes a container, data store, integration or queue, or has a
     flow across several components: usually a sequenceDiagram of the main flow and its error path. Deliver updates
     the diagrams in overview.md to match. -->

## Interfaces and contracts
<!-- Contract first: endpoints or events with request, response and error codes (team envelope), status codes,
     versioning, idempotency, pagination, rate limits. The frontend builds against this contract; changing it after
     approval needs a new approval. "N/A" if no interface changes. -->

## Data changes
<!-- Owner: backend-lead (system-architect reviews). Schema and migrations (expand -> migrate -> contract, backward
     compatible), backfill, indexes, retention. When tables or columns change, draw them as a Mermaid erDiagram:
     the new and changed tables with their keys and the columns that change, plus the tables they link to, so a
     developer sees the data model at stop 1 without reading the migration. "N/A" if none.
```mermaid
erDiagram
  PRODUCT ||--o{ PRODUCT_APPROVAL : "has history"
  USER ||--o{ PRODUCT_APPROVAL : "decides"
  PRODUCT {
    uuid id PK
    string status "Draft | Pending | Approved | Rejected"
    string reject_reason "new, nullable"
  }
  PRODUCT_APPROVAL {
    uuid id PK
    uuid product_id FK
    uuid user_id FK
    string decision
    datetime decided_at
  }
``` -->

## Security and privacy
<!-- Threat model. Required for medium and high risk. High risk: a STRIDE table, e.g.
| Threat (STRIDE) | Asset / entry point | Mitigation | Requirement / test |
|---|---|---|---|
| Spoofing | POST /login | rate limit + MFA | FR-4 / AC-6 |
     Also: authentication, authorisation, input validation, secrets, personal data, audit logging. -->

## Observability
<!-- Logs, metrics, traces, alerts and the SLO this change affects. -->

## Alternatives considered
<!-- Rejected options and why. A significant new decision: add an ADR with status "proposed" for people to accept. -->

## Feasibility review
<!-- backend-lead, frontend-lead, devops-engineer (medium and high risk): concerns, estimates, open technical
     questions; the architect resolves them. -->
