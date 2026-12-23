# Writing specs that agents can build and test

Contents: Requirements · Acceptance criteria · Non-functional requirements · Spec delta · Clarifications

## Requirements (EARS sentence patterns)
- One behaviour per FR, written with "shall".
- Name the trigger, state or condition. Never "should", "fast" or "user-friendly".

| Pattern | Template |
|---|---|
| Event | When <trigger>, the system shall <response>. |
| State | While <state>, the system shall <response>. |
| Unwanted | If <condition>, then the system shall <response>. |
| Optional | Where <feature is included>, the system shall <response>. |
| Always | The system shall <response>. |

```text
BAD:  - FR-1: Approving products should be easy and safe.
GOOD: - FR-1: When a user with ApproveProducts approves a Draft product, the system shall set it to Active and
        record an Approved history row.
GOOD: - FR-2: If the approver created the product, then the system shall refuse the approval.
GOOD: - FR-3: While a product is Active, the system shall refuse approve and reject.
```

## Acceptance criteria
- One observable outcome per criterion; reference its FR ids; Given/When/Then in English.
- The outcome is what the API returns: status, `success`, `errorCode`, and the data that changed.
- Cover:
  - the success path;
  - every error code the endpoint can return (`references/backend/api-contract.md`);
  - the missing permission (403);
  - empty and limit values.

```text
BAD:  - AC-1: Approve works.
GOOD: - [ ] AC-1 (FR-1): Given a Draft product created by another user, when a user with ApproveProducts calls
        PUT /api/v1/products/{id}/approve, then the API returns 200 with success true, the product is Active and
        one Approved history row exists.
GOOD: - [ ] AC-2 (FR-2): Given a Draft product created by the caller, when they approve it, then the API returns
        400 with errorCode Product.ChangeStatus.CannotApproveOwnProduct and nothing changes.
GOOD: - [ ] AC-3 (FR-3): Given an Active product, when it is approved, then the API returns 400 with errorCode
        Product.ChangeStatus.InvalidStatusTransition.
```

## Non-functional requirements
- Give a number or a pass/fail check, and say where it is measured.

```text
BAD:  - NFR-1: The list must be fast.
GOOD: - NFR-1: GET /api/v1/products returns in <= 500 ms at p95 with 100,000 products and Length=100
        (measured on staging, /metrics).
GOOD: - NFR-2: Import of a 5 MB product file finishes in <= 30 s and saves nothing when any row is invalid.
```

## Spec delta (living specs)
- List every capability the change touches in the front matter: `capabilities: [products]`.
- Describe behaviour changes only, never implementation.

```markdown
## Spec delta
### products
- ADDED: Requirement Self-approval: If the approver created the product, then the system shall refuse the approval.
- MODIFIED: Requirement Approve: Only Draft products can be approved (was: Draft and Rejected).
- REMOVED: Requirement Auto-approve for admins (ADR-0007).
```

## Clarifications
- Ask at most 5 questions, highest impact first, each with 2-4 concrete options.
- Record each answer with the date under Clarifications, then update the requirement it affects.

```markdown
## Clarifications
- 2026-12-22 Q: Can a Rejected product be edited and sent again? A: Yes, it returns to Draft on update. -> FR-4, AC-5
```
