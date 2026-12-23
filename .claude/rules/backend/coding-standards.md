---
paths:
  - "**/*.cs"
---
# C# and ASP.NET Core coding standard

## Style and naming
- Formatting comes from `.editorconfig` and `dotnet format`, not by hand. A new solution starts from
  `.claude/templates/dotnet/.editorconfig`.
- Namespaces: an existing solution keeps its style (block-scoped `namespace X { }`); a new solution uses file-scoped
  `namespace X;`. `using` directives go outside the namespace. 4 spaces, one statement per line.
- PascalCase for types, members and constants; camelCase for parameters and locals; `_camelCase` for private fields;
  interfaces start with `I`. Suffixes carry meaning: `Controller`, `Service`, `Req`/`Res`, `ReqDto`/`ResDto`,
  `Configuration`, `Helper`, `Job`, `Constants`.
- One public type per file. The one exception: a service interface sits right above its implementation.
- Locals use `var` (team style), including `foreach` variables. Write the type only where `var` cannot be used.
- Primary constructors for controllers and services. Controllers: `(logger, mapper, services)` passed to `BaseController`.
- Nullable: keep each project's setting, new projects turn it on; never silence a warning with `!` without a comment.
- No magic strings or numbers: config keys, cache keys, error codes, permissions and formats are constants in Common.
- Short methods with one level of abstraction. `#region` may group members; a file that needs many regions is too
  big: split it into classes. Comments say why, not what. No commented-out code.

## Async
- Async for I/O: `FirstOrDefaultAsync`, `ToListAsync`, `AnyAsync`, the repository's async methods. No new synchronous
  `ToList()`/`ToArray()` on a database query, never `.Result` or `.Wait()`. Paging goes through `Pagination<T>` as it is.
- The building blocks take no `CancellationToken`. Adding one (and an async `Pagination<T>`) is one solution-wide
  change, never part of a feature.
- No `async void`, no `Task.Run` around synchronous code.

## Data access
- Reads are written in LINQ query syntax with explicit `join`s and end in `select new XxxResDto { ... }` with only
  the columns needed (no tracking). Left join in query syntax: `join s in suppliers on p.SupplierId equals s.Id into ls
  from s in ls.DefaultIfEmpty()`.
- Avoid `Include`: use it only to load an entity with its children that you are about to change and save.
- No query inside a loop (N+1): join the data in one query, or load it once and look it up in memory.
- Every list is paged with a maximum page size; nothing returns an unbounded collection.
- Search on indexed columns: do not wrap the column in `ToLower()`/`ToUpper()` (it defeats the index); rely on a
  case-insensitive collation.
- One `SaveChanges` per operation, which is already one transaction. An explicit transaction only when one save is
  not enough (several saves, or a value read in the operation decides what is written), inside the execution strategy.
- Raw SQL only with parameters. Never dispose the injected unit of work or DbContext yourself.

## Errors and logging
- Validate before you change anything; return the error code at the first failure.
- Unexpected exceptions: each controller action catches `Exception`, logs it, sets the action's `Exception` code and
  returns `InternalServerError(response)`. Services catch only what they can turn into an error code (a failed
  transaction -> rollback -> error code).
- Log with message templates and the exception as the first argument:
  `logger.LogError(ex, "Approve order {OrderId} failed", orderId)`. Never interpolate into the template, never log
  passwords, tokens, secrets or personal data.
- Time in UTC through one clock (`TimeProvider` or the project's helper); store `DateTimeOffset`. No `DateTime.Now`.

## Configuration and security
- Secrets never in `appsettings*.json` or code: user secrets in development, environment variables or a vault in
  production. `appsettings.json` keeps the keys with empty values.
- New settings: strongly typed options with `ValidateDataAnnotations()` and `ValidateOnStart()`.
- CORS lists the allowed origins from configuration. Never `SetIsOriginAllowed(_ => true)` with credentials.
- Every request model is validated (`[Required]`, `[MaxLength]` matching the column, `[EnumDataType]`, file size and
  extension). Keep request body limits finite.
- Ids come from the route; the service checks the caller may act on that row.
- `HttpClient` only from `IHttpClientFactory` (typed clients), never `new HttpClient()`.
- No new NuGet package and no major version upgrade inside a feature; that is a separate change.
