# Code review checklist (backend)

Contents: Order of review · Team checks · Severity · Finding format

## Order of review
1. Scope: only the files in the plan. Anything else is a Deviation, or it goes.
2. Behaviour: every acceptance criterion is met, and every error code in the spec is returned in the right case.
3. Tests: one test per error code plus the success path; nothing skipped or weakened.
4. Team standard: the checks below (`.claude/rules/backend/`, `.claude/references/backend/`).
5. Readability: names, short methods, no dead or commented-out code, no debug leftovers.

## Team checks
- **Layers:**
  - controller -> service -> unit of work only;
  - no entity outside the service;
  - `Req`/`Res` only in Server, `ReqDto`/`ResDto` only in BusinessLogic.
- **Controller:**
  - one `try/catch` per action, with the action's `Exception` code and `InternalServerError`;
  - `TrimData()` on bodies; ids from the route; user id and role claims from the token.
- **Contract:**
  - route, verb and envelope as in `references/backend/api-contract.md`;
  - every error code is declared in `<Feature>ControllerMS`;
  - no existing code renamed.
- **Permissions:**
  - new permissions are in `PermissionConstants.All` and in the roles' `AllowedPermissions`;
  - the migration carries the role claims;
  - row-level rights are checked in the service.
- **Reads:**
  - query syntax with `join`, ending in `select new ...ResDto`;
  - no `Include` for reads; no query inside a loop;
  - lists through `Pagination<T>`;
  - an unknown `SortColumn` returns `InvalidColumnName`.
- **Writes:**
  - validate everything first, then build the entity property by property;
  - one `SaveChanges`;
  - `ClearCache<T>()` after writing a cached table;
  - status changes go through `ChangeStatus` (source state, actor, history row);
  - an explicit transaction only when one save is not enough, inside the execution strategy, without
    `unitOfWork.Dispose()`.
- **Data:**
  - entity with navigation properties, configuration with the query filter, `ApplyConfiguration`;
  - the migration's SQL has been read (`references/backend/deployment.md`).
- **Security and config:**
  - no secret in code or `appsettings*.json`; new keys in `ConfigKeys`;
  - request models validated (`[Required]`, `[MaxLength]` matching the column, `[EnumDataType]`, file checks);
  - raw SQL only with parameters.
- **Logging:**
  - `LogError(ex, "...")` with ids;
  - no personal data, passwords or tokens.

## Severity
| Important (must fix before merge) | Nit (optional, at most 5) |
|---|---|
| wrong behaviour, a criterion not met, a wrong or missing error code | naming, small readability |
| missing permission or row-level check, secret committed, SQL injection | a simpler alternative |
| contract change not in the spec, breaking migration, data loss | an extra test idea |
| missing test for an error code or criterion | |

## Finding format
```markdown
| # | Reviewer | Severity | Where | Finding | Status |
|---|---|---|---|---|---|
| 1 | code-reviewer | Important | Services/ProductService.cs:142 | ChangeStatus approves from any state; check `product.Status == Draft` and return InvalidStatusTransition | open |
| 2 | code-reviewer | Nit | Controllers/V1/ProductController.cs:40 | `res` -> `response`, as in the other controllers | open |
```
- Confirm every Important finding in the code before reporting it; drop guesses.
