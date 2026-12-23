# Team standards

The standards the agents follow for .NET and React. Overview: [README](../README.md).

## The team's backend standard

The standard for a layered .NET API, **Server → BusinessLogic → Repositories → DataAccess** (plus Common), written
from the team's reference repository. It is shared by every project: what is specific to one repository goes into
`rules/backend/project.md`, never into the shared standard. When an existing repository does something differently,
the AI follows the repository and records the difference in `report.md`.

**Rules** (`rules/backend/`), loaded automatically when the AI edits a `.cs` file:
- `architecture.md`: layers and dependency direction; where Req/Res, DTOs and entities live; the contract between
  controller and service (envelope `ExecutionRes`/`ResultRes`/`PaginationResultRes`, error codes
  `Feature.Action.Reason`); permissions; status workflows; the order to write a feature in.
- `coding-standards.md`:
  - style: `var` everywhere; block-scoped namespaces in existing repositories, file-scoped in new solutions;
    `#region` allowed;
  - reads with `join` + `select new ...ResDto`, `Include` kept to a minimum;
  - one `SaveChanges` per operation;
  - one `try/catch` per controller action;
  - configuration and security.
- `testing.md`: one test per error code, endpoint tests, Testcontainers. Loaded only for test projects.

**References** (`references/backend/`), read by agents when needed:
- `feature-flow.md`: one feature through every layer, with code that has been compiled. The last section lists
  where it deliberately differs from the reference repository, and why.
- `api-contract.md`: routes, verbs, list parameters, response JSON, which changes break the client; sign-in for a
  web client (refresh token in an HttpOnly cookie).
- `excel-import-export.md`: Excel import and export from a template.
- `deployment.md`: Docker image, configuration through environment variables, migrations, monitoring.

**`.editorconfig`** (`templates/dotnet/`): style for a new solution. Copy it to the solution root and run
`dotnet format`. To check style in CI, add `dotnet format --verify-no-changes` to the `verify` job.

`dotnet ef database update`/`drop` and `efbundle` always ask before running.

## React frontend and two repositories

The team's React standard: React 19 + Vite + TypeScript (strict), TanStack Router and TanStack Query, Ant Design 6,
React Hook Form + Zod, an API client typed from the backend's OpenAPI file. Every code sample was run: it type-checks, passes
ESLint and passes its tests.

**Rules** (`rules/frontend/`), loaded automatically when the AI edits a `.ts` or `.tsx` file:
- `react.md`: folder structure by feature (a feature never imports another), components, where state lives, when
  not to use `useEffect`, TypeScript and naming, accessibility.
- `data.md`: calling the API through the generated client and the team envelope (`errorCode`, `validates`); query
  keys and `queryOptions`; mutations and cache invalidation; one error toast; forms; list state in the URL; sign-in
  and permissions.
- `testing.md`: test like a user (roles and labels), MSW for the network, one test per error code. Loaded only for
  test files.

**References** (`references/frontend/`), read by agents when needed:
- `feature-flow.md`: one feature (list with paging, create, edit, approve) step by step, each step with its code,
  why, and the source of the practice.
- `react.md`: versions, project layout, Vite/TypeScript/ESLint setup, shared code (API client, errors, permissions,
  Ant Design form fields), test utilities, common mistakes, the two-repository flow, and the sources.
- `sign-in.md`: access token in memory, refresh token in an HttpOnly cookie, refresh on 401 and after a reload.
  It needs an API change described in `references/backend/api-contract.md`, "Sign-in for a web client".

The React `verify` line needs the `lint`, `typecheck`, `test`, `build` (and `api:generate`) scripts in
`package.json`; a sample is in `references/frontend/react.md`.

When the API and the web app live in two repositories, the contract between them is the OpenAPI file the API
generates at build time and commits as `openapi/v1.json`:

1. **API repository.** You + manager + PO write the spec, then `spectra approve --run`. The agents build the API and
   generate `openapi/v1.json`; the PR merges itself when CI is green.
2. **Web repository.** Create the spec from the API repository's spec instead of rewriting it:
   ```bash
   spectra new checkout-ui --from ../shop-api/docs/features/0007-checkout
   ```
   The spec is copied with `status: draft` and an `upstream:` line pointing to the API repository. You edit the
   web-specific parts (screens, states) and run `spectra approve --run` in the web repository yourself. The kit never
   carries an approval over from the other repository.
3. The web `design.md` records the contract version (API commit or tag). The agents copy `openapi/v1.json`, run
   `npm run api:generate`, and mock the API with MSW if it is not deployed yet. If a field is missing, the AI stops
   and writes it in `report.md` to be fixed in the API repository; it never invents one.

