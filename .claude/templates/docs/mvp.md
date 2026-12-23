---
doc: mvp
source: human             # written by people (with /spectra-specify --mvp); approved with: spectra approve mvp
status: draft
created: {{DATE}}
---

# MVP: {{TITLE}}

<!-- The features of the first release, built one after another in the order below: each one gets its own spec,
     its own pull request, and builds on the code the ones before it merged. People approve all of them at once:
     spectra approve mvp --run --no-stops (or without --no-stops to stop after design and plan of each feature). -->

## Goal
<!-- What the first release must let users do, and how we will know it works. -->

## Features
<!-- In build order, foundations first (sign-in and permissions, then the main data, then the processes on it).
     One feature = one flow a user can complete. A big one is split into Slices inside its own spec.
1. 0001-login - sign in with Microsoft, roles and permissions
2. 0002-products - create, edit and list products
3. 0003-product-approval - managers approve or reject products (needs 0001, 0002) -->

## Out of scope for the MVP
<!-- What waits for later releases. -->
