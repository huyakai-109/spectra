# API contract: how the team's endpoints look

Taken from the reference monolith (19 controllers). The spec's Design > Interfaces section describes every new or
changed endpoint in this shape; backend and frontend both build to it.

## Routes and verbs
- Base route: `api/v{version:apiVersion}/<feature-plural-kebab>` with `[ApiVersion("1.0")]`, for example
  `api/v1/fee-notes`.
  - Version 1.0 is assumed when none is given.
  - The version can also come from the `x-api-version` header.
  - Controllers live in `Controllers/V1`.

| Action | Verb and route | Input | Success (200) |
|---|---|---|---|
| List | `GET /` | query: list parameters + feature filters | `PaginationResultRes<List<XRes>>` |
| Detail | `GET /{id}` | - | `ResultRes<XRes>` or `ResultRes<XDetailRes>` |
| Create | `POST /` | JSON `CreateXReq` | `ResultRes<string>`; `ResultRes<long?>` only when the client needs the new id |
| Update | `PUT /{id}` | JSON `UpdateXReq`, no id in the body | `ResultRes<string>` |
| Delete | `DELETE /{id}` | - | `ResultRes<string>` |
| Status change | `PUT /{id}/<action>`: `submit`, `review`, `approve`, `reject`, `cancel`, ... | a body only when the action needs input (reject: `Note`) | `ResultRes<string>` |
| Child data | `GET /{id}/<children>`, `POST /{id}/<children>` | - / JSON | `ResultRes<...>` |
| Export | `GET /export-excel` (list filters in the query), `GET /export-template-excel`, `GET /{id}/export-pdf` | - | the file |
| Import | `POST /import-excel` | `multipart/form-data` with `File` | `ResultRes<string>` |

- Routes are kebab-case.
- Ids are `long` and come from the route.
- The current user always comes from the token, never from the body.

## List parameters (`SearchReq`)
| Name | Meaning |
|---|---|
| `Start` | page number, from 1 (default 1) |
| `Length` | page size (default 10, capped at 100 by `Pagination<T>`) |
| `Keyword` | trimmed, at most 100 characters |
| `SortColumn` | a property name of the result, case-insensitive. An unknown name returns 400 `<Feature>.Get.InvalidColumnName`. |
| `Ascending` | default `true` |

Feature filters are added to `<Feature>SearchReq`, for example `Status`, `FromDate`, `ToDate`.

## Responses
JSON is camelCase and enums are numbers (ASP.NET Core defaults).
```json
// 200 list
{ "success": true, "errorCode": null, "error": null, "validates": null,
  "result": [ { "id": 12, "code": "P001", "status": 2 } ],
  "pagination": { "pageNumber": 1, "pageSize": 10, "totalPages": 3, "totalItems": 25, "currentCount": 0 } }

// 400 business rule: the service returned an error code
{ "success": false, "errorCode": "Product.Create.CodeAlreadyExisted", "error": null, "validates": null, "result": null }

// 400 model validation (ModelValidationFilter): no error code
{ "success": false, "errorCode": null, "error": "Invalid input",
  "validates": [ { "key": "Code", "errors": [ "The Code field is required." ] } ] }

// 500 unexpected: the action's Exception code
{ "success": false, "errorCode": "Product.Create.Exception", "error": "Something went wrong. Please try again later" }
```
- 401 (no or expired token) and 403 (missing policy) come from the authentication pipeline with an empty body.
- The client shows its own message for each `errorCode`; it never shows server text.

## Writing an endpoint in the spec
```text
PUT /api/v1/products/{id}/approve        auth: user; right checked in the service (ApproveProducts claim)
body: none
200: ResultRes<string>
400: Product.ChangeStatus.ProductNotFound | InvalidStatusTransition | UserDoNotHavePermission | CannotApproveOwnProduct
500: Product.ChangeStatus.Exception
```
List every error code the endpoint can return. Each one gets a test (`.claude/rules/backend/testing.md`).

## Sign-in for a web client
A browser app keeps the access token in memory and never sees the refresh token: the API puts it in an HttpOnly
cookie. Frontend side: `.claude/references/frontend/sign-in.md`.

**The reference repository does not do this yet.** Today `auth/login` returns `token` and `refreshToken` in the
body, and `PUT auth/refresh` and `PUT auth/logout` take both in the body (with `deviceUuid`). Refresh also needs the
old access token, which a browser has lost after a reload. A web client would have to keep the refresh token where
script can read it. For a new web client, change the auth endpoints as below; record it as a Deviation in an
existing repository.

| Endpoint | Request | Response |
|---|---|---|
| `POST auth/login` | `{ username, password }` | `ResultRes<{ token }>` + `Set-Cookie` with the refresh token |
| `PUT auth/refresh` | no body; the browser sends the cookie | `ResultRes<{ token }>` + a new `Set-Cookie`; 400 `Auth.RefreshToken.Failed` when the cookie is missing, expired or revoked |
| `PUT auth/logout` | no body | revokes the stored refresh token; `Set-Cookie` that expires the cookie |

- Cookie: `HttpOnly; Secure; SameSite=Strict; Path=/api/v1/auth; Max-Age=<RefreshExpirationDays>`. The path keeps it
  off every other request.
- Refresh finds the user from the stored refresh token (`UserToken`), not from the old access token. It checks
  expiry, `IsActive` and lockout, then replaces the refresh token with a new one (rotation): a stolen old value no
  longer works.
- CORS lists the web app's exact origins with `AllowCredentials()`. The reference repository's
  `SetIsOriginAllowed(_ => true)` with credentials lets any site call the API with the user's cookie: never ship it
  (`.claude/rules/backend/coding-standards.md`).
- `SameSite=Strict` needs the web app and the API on the same site (`app.example.com` and `api.example.com`). On two
  different sites the cookie needs `SameSite=None` and a CSRF token on refresh and logout: decide it in design.md.
- Other clients (mobile, scripts) can keep the body flow on separate endpoints; the web endpoints never return the
  refresh token in a body.

## Compatibility
- **Compatible:**
  - a new endpoint;
  - a new optional request field;
  - a new response field;
  - a new error code.
- **Breaking:** coordinate with the client before merging, or add the new shape under a new version.
  - renaming or removing a route, field or error code;
  - making a field required;
  - changing a status code or an enum value.
- A contract change after the spec is approved needs a new approval; report it as a Deviation.
