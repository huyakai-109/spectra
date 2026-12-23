---
paths:
  - "src/**/*.{ts,tsx}"
---
# React: components, state, structure

Stack: React 19, Vite 8, TypeScript strict, TanStack Router 1 (file routes), TanStack Query 5, React Hook Form 7 +
Zod 4, Ant Design 6. React Compiler off, its lint rules on. Data rules: `data.md`.
Walkthrough: `.claude/references/frontend/feature-flow.md`. Setup and shared code: `.claude/references/frontend/react.md`.

## Structure
- `src/features/<feature>/api/` (keys, query options, mutation hooks, schema, types) and
  `src/features/<feature>/components/`. Routes in `src/routes/` are thin: load data, compose features.
- Shared code only in `src/lib`, `src/components`, `src/config`, `src/app`. A feature never imports another feature;
  shared code never imports a feature or a route (ESLint enforces both). Needed by two features: move it to shared code.
- Keep files next to what uses them; start inside the feature, move up only when a second user appears.
- File and folder names in kebab-case; components in PascalCase; hooks `useXxx`; constants `SCREAMING_SNAKE_CASE`.
  Import files directly; no `index.ts` barrels.

## Ant Design
- Use antd components directly (`Table`, `Button`, `Alert`, `Layout`...); do not wrap them one by one.
- Team combinations live in shared code: form fields bound to React Hook Form (`src/components/ui/form-fields.tsx`),
  notifications (`notify` from `src/lib/notify.tsx`), providers (`src/app/providers.tsx`).
- Style with antd tokens (`ConfigProvider theme`) and component props; no global CSS overrides of `.ant-*` classes.

## Components
- Function components with named exports. Props type named `<Component>Props`, declared with `type`.
- One job per component. A screen splits into a route (data), containers (mutations, navigation) and presentational
  parts (props in, JSX out).
- Never call a component as a function; never define a component inside another component.
- Compose with `children` before adding boolean props; a prop that switches a component's whole behaviour is two
  components.
- A list item that opens a page is a real `<Link>` (new tab, keyboard), never a row `onClick` that navigates.

## State
- Pick the smallest home: local state, then lifted to the nearest common parent, then context for app-wide values
  (signed-in user, theme). No global store until context is not enough.
- Server data lives only in the query cache. URL state (page, filters, sort, selected tab) lives in the URL.
- Never store what can be computed during render; never keep the same data in two places; group values that
  change together; keep state flat.

## Effects and hooks
- Components and hooks are pure while rendering; never mutate props, state or hook arguments.
- Hooks only at the top level of a component or hook.
- No `useEffect` to derive a value (compute it), to react to a click or submit (event handler), to fetch data
  (query) or to reset state on a prop change (`key`). An effect only synchronises with something outside React.
- A custom hook shares logic, not state; name it for its purpose (`useDebouncedValue`), never a lifecycle wrapper
  (`useMount`). A function that calls no hook is not named `use...`.

## TypeScript and style
- `strict` and `noUncheckedIndexedAccess` on. No `any`; `unknown` plus a check instead. `type` over `interface`;
  string-literal unions over `enum` (API enums come from the generated schema).
- Full names, no abbreviations (`product`, not `p`; `pagination`, not `pg`).
- Comments say why, never what; at most a few lines. Reuse a helper in `src/lib` before writing a new one.
- No new dependency inside a feature; propose it in the design.

## Accessibility
- Use the right element (`button`, `a`, `label`, `table`, headings in order) before any `aria-*` attribute.
- Every field has a label; an error is linked with `aria-describedby` and the input has `aria-invalid` (the shared
  form fields do both).
- Every action works with the keyboard; focus is visible.
