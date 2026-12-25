---
doc: spec
source: human             # written by people (you, manager, PO, architect); AI changes it only with your confirmation
id: "{{ID}}"
title: {{TITLE}}
status: todo              # todo -> draft when written -> approved by a person: spectra approve
risk: ""                  # optional: low | medium | high (the AI classifies it if empty; it may raise it, not lower it)
jira: ""                  # optional ticket key, e.g. ABC-123: it goes into the commits and the PR title
created: {{DATE}}
---

# Spec: {{TITLE}}

<!-- Written by PEOPLE in plain language (/spectra-specify helps). After `spectra approve` the AI team builds from it:
     step by step (/spectra-design, /spectra-plan, /spectra-build) or on its own with --run, stopping for you after the design
     and the plan (--no-stops: straight to the pull request). So answer here everything the team must not guess. The AI writes requirements.md, design.md, tasks.md and
     report.md next to this file and traces every requirement back to a section here. -->

## Goal
<!-- The problem, who has it, and the outcome we want. How we will know it worked (a number if possible). -->

## Users
<!-- Who uses it, in which situation. -->

## What it should do
<!-- The behaviour, as user stories, steps of a flow, screens or bullet points. Include what happens on errors. -->

## Business rules
<!-- Rules, limits, calculations, permissions: who may do what. -->

## Acceptance examples
<!-- Concrete examples the result must pass, e.g.
- A registered user enters the right password -> they are logged in and see the dashboard.
- Five wrong passwords in 10 minutes -> the account is locked for 15 minutes and an email is sent. -->

## Mockups
<!-- For screens: clickable HTML mockups of the core flows in mockups/ next to this file (/spectra-specify asks the
     ux-designer to make them; open them in a browser and iterate until they feel right). They are part of this spec:
     the team builds to them and changing them after approval needs approval again. List them, e.g.
- mockups/checkout.html - cart -> address -> payment -> confirmation, with the error and empty states -->

## Slices
<!-- Optional, for bigger features: the order to build it in, each slice something you can try. The AI builds one
     slice, opens a draft PR and stops so you can look; you continue with `spectra approve slice --run`, change the spec,
     or start over with `spectra restart --reason "..."`. The last slice merges by itself when CI is green. Leave empty to build it in one go.
1. Pay with a saved card
2. Add a new card, with validation and 3-D Secure
3. Refunds from the order page -->

## Design and technical notes
<!-- Optional: links to UI designs (Figma), APIs to use, decisions the architect already took, constraints
     (performance, devices, deadlines, data rules). -->

## Out of scope
<!-- What this feature deliberately does not do. -->

## Open questions
<!-- Must be empty before approval: the AI runs without you. -->
