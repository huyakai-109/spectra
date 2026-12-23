---
paths:
  - "**/*.Tests/**/*.cs"
  - "tests/**/*.cs"
---
# Backend tests

- Test project: `tests/<Prefix>.Tests` (xUnit), added to the solution. The reference monolith has none yet: the
  first feature that needs tests creates it once and records the decision in report.md. Assertions with xUnit `Assert`, Shouldly or AwesomeAssertions; not FluentAssertions 8 or
  later (paid for commercial use).
- Services are tested first: every error code a method can return gets a test, plus the success path.
  Name: `<Method>_Returns<Code>_When<Condition>`, for example `Update_ReturnsNameAlreadyExisted_WhenAnotherRowHasTheName`.
- Run against the real database engine with Testcontainers and the migrations applied; never the EF in-memory provider.
- Endpoint tests go through HTTP (`WebApplicationFactory<Program>`) and assert the envelope: status, `Success`,
  `ErrorCode`, and the permission policy (403 without it).
- Arrange, act, assert; one behaviour per test; no dependency on order, clock or network (inject the clock).
- Tag each test with its acceptance criterion: `[Trait("AC", "AC-2")]`.
- Never delete, skip or weaken a failing test to get green.
