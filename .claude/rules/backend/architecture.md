---
paths:
  - "**/*.cs"
  - "**/*.csproj"
---
# Backend architecture: layered ASP.NET Core API

The team standard for every .NET API. In an existing repository, read two features end to end first; where it differs,
follow the repository, note it in report.md, and never mix two styles in one feature.

## Layers, one direction
```
Presentation   <Prefix>.Server          HTTP only: routes, auth attributes, binding, Req/Res, mapping, response envelope
     |
Application    <Prefix>.BusinessLogic   business rules, validation, orchestration, DTOs, jobs, outbound clients, cache
     |
Persistence    <Prefix>.Repositories    unit of work, generic repository, transaction boundary
     |
Data           <Prefix>.DataAccess      entities, EF configurations, DbContext, migrations, seed data
Common         <Prefix>.Common          constants, enums, error codes, pure helpers: used by all, uses none
```
- A project references only the layer below it and Common: no cycles, no shortcut (a controller never touches the
  unit of work, a service never builds an HTTP response).
- Request: `Req` -> mapper -> `ReqDto` -> service -> unit of work -> `Entity`. Response: query projects to `ResDto` ->
  mapper -> `Res` -> envelope.

## Type boundaries
- Entities stay below Application: never in a DTO, a controller signature or a response.
- `Req`/`Res` stay in Presentation; `ReqDto`/`ResDto` never reach the client. Keep both even when they look the same:
  the wire contract and the business model change for different reasons.
- `HttpContext`, `ClaimsPrincipal` and `IFormFile` stay in Presentation. The controller reads the user id, roles and
  files and passes them to the service as plain values on the DTO.

## Contracts between layers
- **Controller action:** bind -> `TrimData()` -> map -> call one service method -> map -> wrap in the envelope,
  inside one `try/catch` that returns the action's `Exception` code with `InternalServerError`. No business rule,
  no query, no loop over data.
- **Service protocol:** command returns `Task<string>` (empty = success, else an error code); single read returns
  `Task<(string, TResDto?)>`; list returns `Pagination<TResDto>` built with `new Pagination<T>(query, Start, Length)`.
  Expected failures are error codes, never exceptions.
- **Envelope:** every endpoint returns `ExecutionRes` / `ResultRes<T>` / `PaginationResultRes<T>`
  (`Success`, `ErrorCode`, `Error`, `Validates`, `Result`, `Pagination`); only file downloads differ.
  Status: 200 success; 400 with an error code for validation and business failures; 401/403 from the auth
  pipeline; 500 for the unexpected.
- **Error codes** are `"<Feature>.<Action>.<Reason>"` constants in `Common/Messages/<Feature>ControllerMS`, one nested
  class per action, each with an `Exception` code. They are the contract with the client: adding one is safe,
  renaming or removing one is a breaking change.

## Cross-cutting placement
- Authentication is on by default (a base controller with `[Authorize]`); anonymous endpoints are explicit.
  A feature-wide right is an `[Authorize(Policy = PermissionConstants.<Feature>.<Permission>)]` on the action. A right
  that depends on the row (owner, member role, status) is checked in the service, from the user id and role claims
  the controller passes in, and returns `UserDoNotHavePermission`.
- Status workflows: one `ChangeStatus(dto)` service method with the target status. Each case checks the allowed
  source state (`InvalidStatusTransition`), who may do it, and sets the history action; then one `SaveChanges`
  saves the status, the history row and the notifications. Each transition is its own `PUT {id}/<action>` endpoint.
- Lookup tables are read through `ICacheService`; after writing one, call `ClearCache<T>()`.
- The composition root is one extension method per concern in `Server/Configurations` (security, services,
  versioning, swagger, telemetry); `Program.cs` only calls them. Services touching data are scoped.
- Jobs, outbound API clients (typed `HttpClient`), file storage and cache are Application services behind an
  interface. A job creates its own scope and never uses `HttpContext`.
- No new architectural pattern (mediator, CQRS, a second ORM or mapper, a new layer) inside a feature: write an ADR.

## A new feature, in this order
1. Common: error codes, enums, permissions: in `PermissionConstants.All` and in the roles' `AllowedPermissions`
   (seeded role claims, so they need the migration of step 2).
2. Data: entity with navigation properties, configuration (relations, query filter), `ApplyConfiguration` in the
   DbContext, migration.
3. Application: DTOs, `I<Feature>Service` + `<Feature>Service`, DI registration.
4. Presentation: Req/Res models, mapping profile, controller.

Full walkthrough with code: `.claude/references/backend/feature-flow.md`. Endpoint shapes and error codes:
`api-contract.md`; Excel import/export: `excel-import-export.md`; config, migrations, image: `deployment.md` (same folder).
