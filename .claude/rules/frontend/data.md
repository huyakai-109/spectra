---
paths:
  - "src/**/*.{ts,tsx}"
---
# React: API, data, forms

## Calling the API
- Only through `api` (`src/lib/api-client.ts`), typed from `openapi/v1.json` (`npm run api:generate`). Never edit
  `src/api/generated/`; never call `fetch` or another HTTP client directly. Sign-in calls use `authApi`.
- Wrap every call in `call(...)`: the envelope on `success: true`, else `ApiError { status, errorCode, validates }`.
- Lists send the API's list parameters (`Start` = 1-based page, `Length`, `Keyword`, `SortColumn`, `Ascending`).

## Queries
- Per feature, one key factory from generic to specific: `all`, `lists()`, `list(search)`, `details()`,
  `detail(id)`. Never type a key array by hand outside it.
- Export `queryOptions(...)` factories, not custom `useXxx` query hooks. Components call
  `useSuspenseQuery(xxxQueryOptions(...))`; route loaders call `ensureQueryData` with the same factory.
- Every value the query function uses is in the key. Transform with `select`, never with an effect.
- Global defaults live in `src/lib/query-client.ts`; override `staleTime` per query only with a reason.

## Mutations
- One `useXxx` hook per write, in its own file. Variables are one object (`{ id, values }`).
- In `useMutation`: the cache logic. `onSuccess` returns `invalidateQueries(...)` (lists, and the detail it
  changed) so the mutation stays pending until data reloads. Prefer invalidation to `setQueryData`.
- In `mutate(values, { onSuccess, onError })`: UI reactions (notification, navigation, field errors).
- Use `mutate`; `mutateAsync` only to chain or run mutations together, with its own `catch`.
- The submit button shows `loading={mutation.isPending}` (antd blocks clicks while loading).

## Errors
- The query client handles errors once: 401 signs out to `/login`; others show `messageFor(error)`. Never show a
  second notification for the same error. Notify through `notify`, never antd's `notification` or `message`.
- A mutation that shows its own errors sets `meta: { handlesErrors: true }`.
- `src/lib/error-messages.ts` maps each `errorCode` the screens show to text; never show server text or a raw code.
- Each route has `pendingComponent` and `errorComponent`; every screen handles loading, empty, error, success.

## Forms
- React Hook Form + `zodResolver`, fields from `src/components/ui/form-fields.tsx` inside
  `<Form layout="vertical" component={false}>`. Never antd's own form state (`Form.Item name`, `form.validateFields`).
- One schema per form in `api/<feature>-schema.ts`, with the API's limits (`[Required]`, `[MaxLength]`, `[Range]`);
  a typed mapper proves it produces the API request type.
- Create and edit share one fields component; each wraps it with its own mutation.
- An edit form renders only after its data has loaded and starts from it (`defaultValues`); never copy query data
  into state with an effect.
- On error call `applyServerErrors`: `validates` to their fields, a known `errorCode` to its field, else `root.server`.

## Lists and URLs
- Page, page size, keyword, filters and sort live in the URL: a Zod `validateSearch` with `.default()` (optional
  when navigating) and `.catch()` (a bad value falls back); `stripSearchParams(defaults)` keeps defaults out.
- The table reads them and changes them through the router (`navigate({ search })` or `<Link search>`).

## Sign-in and permissions
- The access token lives in memory only (`src/lib/auth.ts`). The refresh token is an HttpOnly cookie the API sets;
  the page never reads or stores it. How and why: `.claude/references/frontend/sign-in.md`.
- A 401 refreshes once for all waiting calls, then resends them (`api-client.ts`). After a reload, `_app` refreshes
  before sending the user to `/login`. After sign-in, `redirect` goes only to a path on this site.
- Hide actions with `<Can permission policy>`; the API still checks every call.
- Read settings through `src/config/env.ts` (Zod, at start-up). A `VITE_` variable ships to the browser: no secrets.
