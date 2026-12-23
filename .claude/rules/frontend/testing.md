---
paths:
  - "src/**/*.test.{ts,tsx}"
  - "e2e/**/*.ts"
---
# React tests

- Vitest (jsdom) + Testing Library + MSW; the Testing Library and jest-dom ESLint plugins are on. Name each test
  after its acceptance criterion: `test("AC-3: ...", ...)`.
- Test what the user sees and does, never component state, hooks or props.
- Queries: `getByRole` first (with `name`), then `getByLabelText`, then visible text; `getByTestId` last. Never
  `container.querySelector`. Use `screen`.
- Present: `getBy`/`findBy`. Absent: `queryBy` + `not.toBeInTheDocument()`. Appears after loading: `findBy`, not
  `waitFor`. Inside `waitFor`: one assertion, no actions.
- Act with `userEvent.setup()`; assert with jest-dom matchers (`toBeDisabled`, `toHaveValue`), not DOM properties.
  Pick an antd Select option with `chooseOption(user, label, option)` from `src/testing/test-utils.tsx`.
- Network through MSW only, never mocked modules or hooks. Handlers return the team envelope (`ok`, `fail` in
  `src/testing/handlers.ts`) and 401 with an empty body without a valid token; `onUnhandledRequest: "error"`;
  the in-memory data resets after each test.
- A screen is tested through its real route with the app's providers: `renderRoute(url)`. No manual `cleanup()`,
  no `act()` around Testing Library calls.
- Per screen: the success path, each error code it handles, server validation errors, required fields, and the
  empty and not-found states.
- Cover each acceptance flow end to end with Playwright in `e2e/`, by roles and labels.
- Never weaken or delete a test to make it pass; fix the code or report a Deviation.
