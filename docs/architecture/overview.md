---
doc: architecture
source: ai
status: todo
---

# Architecture overview: Your product

<!-- The system AS BUILT, written and kept current by the AI (system-architect with the leads and DevOps), arc42 and
     C4, kept lean. Reviewed by people in pull requests. Decisions people take live in docs/architecture/decisions/
     (ADR, MADR format); the AI may add ADRs only with status "proposed". Check: python3 .claude/scripts/spectra.py lint

     System design diagrams: five diagrams in this file (context, containers, runtime, deployment, data model), so anyone
     sees how the system is built without reading code. Mermaid is the only source: GitHub and VS Code draw it, and a
     change shows in the pull request as text. To edit by dragging or to present, import a diagram into draw.io or
     Excalidraw (both import Mermaid); copy a changed diagram back here as Mermaid, never keep a second source.
     How to draw each one: .claude/references/architecture/diagrams.md. Lint warns when a diagram is missing. -->

## 1. Goals and quality goals
| Priority | Quality goal (ISO/IEC 25010) | Scenario / measure |
|----------|------------------------------|--------------------|

## 2. Constraints
<!-- Technical, organisational, regulatory, conventions. -->

## 3. Context (C4 level 1)
<!-- Diagram: who uses the system and which external systems it talks to. One box for the whole system.
```mermaid
%%{init: {"flowchart": {"nodeSpacing": 45, "rankSpacing": 70, "curve": "linear"}}}%%
flowchart LR
  staff([Shop staff]) -- "web browser" --> system[Your product]
  admin([Admin]) -- "web browser" --> system
  system -- "HTTPS/JSON: payments" --> pay[Payment provider]
  system -- "SMTP: emails" --> mail[Email service]
``` -->

## 4. Solution strategy
<!-- Key technology choices, top-level decomposition, how each quality goal is met. -->

## 5. Building blocks (C4 level 2: containers)
<!-- Diagram: the containers this system really has (from the code, configuration and deployment files) and how
     they talk, drawn with the kit's renderer in the kit's drawing style (.claude/references/architecture/diagrams.md: the style
     is fixed, the content is this system's). Write the spec in an spectra-draw block, run
     python3 .claude/scripts/spectra.py draw, and show the picture above it:

![Containers](overview-containers.svg)

<details><summary>Diagram source</summary>

```spectra-draw containers
title: Your product - containers
web   web      "Web app"   [React SPA]     @ 1,2
api   service  "API"       [ASP.NET Core]  @ 2,2
db    db       "Database"  [SQL Server]    @ 3,2
pay   payment  "Payments"  [Stripe]        @ 2,3.3
group system "Your product" [Software System]: api db
web -> api "Use the app [REST]"
api -> db "Read, write [SQL]"
api -> pay "Charge [HTTPS]"
```
</details>

Caption: one sentence on what the picture shows. -->
| Container | Technology | Responsibility | Interfaces |
|-----------|------------|----------------|------------|

## 6. Runtime view
<!-- Diagrams: 2-4 key scenarios as sequence diagrams (sign-in, the main business flow, a background job),
     with the error path that matters.
```mermaid
sequenceDiagram
  actor U as Staff
  participant W as Web app
  participant A as API
  participant D as Database
  U->>W: Approve product
  W->>A: PUT /api/v1/products/{id}/approve
  A->>D: update status, write audit row
  alt own product
    A-->>W: 400 Product.ChangeStatus.CannotApproveOwnProduct
  else ok
    A-->>W: 200
  end
``` -->

## 7. Deployment
<!-- Diagram: where each container runs in production and how a change gets there.
```mermaid
%%{init: {"flowchart": {"nodeSpacing": 45, "rankSpacing": 70, "curve": "linear"}}}%%
flowchart LR
  ci[CI: build, test, image] -- "push image" --> reg[(Container registry)]
  reg -- "deploy" --> stg[Staging]
  reg -- "deploy, people only" --> prod
  subgraph prod[Production]
    lb[Load balancer] --> apiP[API x2]
    apiP --> dbP[(Database, daily backup)]
  end
``` -->
| Environment | Infrastructure | How deployed | Who may deploy |
|-------------|----------------|--------------|----------------|
<!-- dev: Claude may | staging: Claude asks first | production: humans only -->

## 8. Crosscutting concepts
### Domain model
<!-- Main entities and the business rules on them, in a few lines. -->
### Data model
<!-- Owner: backend-lead. Diagram: the database as built, one erDiagram per database (main tables, keys, relations;
     columns that matter, not all of them), with the migration tool and where migrations live. "N/A" if there is
     no database.
```mermaid
erDiagram
  USER ||--o{ PRODUCT : "creates"
  PRODUCT ||--o{ PRODUCT_APPROVAL : "has history"
  USER {
    uuid id PK
    string email UK
    string role
  }
  PRODUCT {
    uuid id PK
    uuid created_by FK
    string status
  }
  PRODUCT_APPROVAL {
    uuid id PK
    uuid product_id FK
    string decision
  }
``` -->
### Security
<!-- Authentication, authorisation model, secrets management, data protection (encryption in transit and at rest),
     input validation, audit logging, system-level threat model (STRIDE), dependency and supply-chain policy. -->
### Backend conventions
<!-- Backend lead: API style and versioning, error format (team envelope, error codes `Feature.Action.Reason`), validation, transactions and
     idempotency, migrations (expand -> migrate -> contract), background jobs, configuration (twelve-factor),
     logging/metrics/tracing (OpenTelemetry), folder layout. "N/A" if there is no backend. -->
### Frontend conventions
<!-- Frontend lead: framework and rendering (SPA/SSR/SSG), routing, state and data fetching, design system and
     styling, forms and validation, accessibility (WCAG 2.2 AA), performance budget (Core Web Vitals at p75:
     LCP <= 2.5 s, INP <= 200 ms, CLS <= 0.1; bundle size), i18n, browser support. "N/A" if there is no frontend. -->
### Test strategy
<!-- Pyramid (unit / integration / contract / end-to-end), tools, coverage target, test data, what the verify
     command runs, what runs in CI only. -->
### Delivery pipeline
<!-- DevOps engineer: branching (trunk-based, feat/NNNN-slug), CI stages and required checks, build once and promote,
     artifact and container registry, infrastructure as code, environments, secrets management, release strategy
     (rolling / blue-green / canary, feature flags), supply chain (pinned actions, SBOM, provenance - SLSA level). -->
### Conventions
<!-- Folder layout, naming, code style, commit messages. -->

## 9. Decisions
| ADR | Title | Status |
|-----|-------|--------|

## 10. Quality scenarios
| Quality goal | Stimulus | Environment | Response | Measure |
|--------------|----------|-------------|----------|---------|

## 11. Operations
<!-- DevOps engineer: SLIs and SLOs with error-budget policy, monitoring and alerting (symptom-based), dashboards,
     on-call and incident process, runbooks, backup and restore (RPO/RTO), disaster recovery, capacity, cost.
     DORA metrics the team tracks. -->

## 12. Risks and technical debt
