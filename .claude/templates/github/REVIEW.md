# Review rules

<!-- Written by people, read by the Claude review on every pull request (.github/workflows/claude-review.yml).
     Edit it to change what the review looks for. Installed by: python3 .claude/scripts/spectra.py init --ci -->

## Passes, in this order

1. **Bugs.** Wrong logic, unhandled errors and edge cases, race conditions, broken error codes or status codes.
2. **Security.** Authorisation on every resource, input validation, secrets, personal data in logs, injection.
3. **Matches the change.** The code does what the feature's `spec.md`, `requirements.md`, `design.md` and
   `tasks.md` say (`docs/features/NNNN-slug/`); a difference is either recorded in `report.md` > Decisions and
   assumptions or is a finding. The API follows the contract in `design.md`.
4. **Tests.** Every acceptance criterion has a test that would fail without the change; no test was weakened,
   skipped or deleted.

## Severity

- **Important:** must be fixed before the merge: a bug, a security problem, a difference from the approved spec or
  contract, a missing test for an acceptance criterion.
- **Nit:** worth fixing, does not block: naming, readability, a small simplification. **At most 5 nits** per review;
  pick the ones that matter most.

## Skip

- Generated files (API clients from OpenAPI, migrations' designer files, lock files) and formatting the linter checks.
- Anything CI already checks: build, tests, lint, secret and dependency scans.
- `docs/` wording, unless it contradicts the code.

## Output

One comment with the findings, Important first, each with the file and line, what is wrong and a suggested fix.
If there is nothing Important, say so in one line. The review never approves or requests changes: people decide.
