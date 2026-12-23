# Sign-in: access token in memory, refresh token in an HttpOnly cookie

How the web app signs in, stays signed in after a reload, and refreshes an expired token, without ever giving
script on the page access to the refresh token. All code passes the sample project's lint, type check and tests.
The refresh logic itself is in `src/lib/api-client.ts` (`.claude/references/frontend/react.md`, "API client").
The API side, which the team's reference repository does not do yet, is in
`.claude/references/backend/api-contract.md`, "Sign-in for a web client".

## Why this design
- `localStorage` and `sessionStorage` can be read by any script on the page, so one injected script steals a
  long-lived token (OWASP, HTML5 Security cheat sheet). An HttpOnly cookie cannot be read by script at all.
- The access token is short-lived and kept in a module variable: gone on reload, but the cookie gets a new one.
- Auth0's token storage guidance and the Infisical frontend (in production) use the same split.

## Flow
- Sign-in: `POST auth/login` returns the access token and sets the cookie.
- A call gets 401: one `PUT auth/refresh` for all waiting calls, then each call is sent again. If refresh fails, the
  401 reaches the query client, which sends the user to `/login`.
- Reload: the token is gone from memory; `_app` refreshes before deciding to show `/login`.
```ts
// src/lib/auth.ts
// Access token: memory only (a module variable), never localStorage or sessionStorage.
// The refresh token is an HttpOnly cookie set by the API: the page can never read it.
let accessToken: string | null = null;

export const getAccessToken = () => accessToken;
export const setAccessToken = (token: string | null) => {
  accessToken = token;
};
```

```tsx
// src/routes/_app.tsx
import { createFileRoute, Outlet, redirect } from "@tanstack/react-router";

import { refreshAccessToken } from "@/lib/api-client";
import { getAccessToken } from "@/lib/auth";
import { permissionsQueryOptions } from "@/lib/permissions";

// Every page under _app needs a signed-in user and their permissions.
// After a reload the token is gone from memory: the refresh cookie gets a new one before going to /login.
export const Route = createFileRoute("/_app")({
  beforeLoad: async ({ location }) => {
    if (!getAccessToken() && !(await refreshAccessToken())) {
      throw redirect({ to: "/login", search: { redirect: location.href } });
    }
  },
  loader: ({ context }) => context.queryClient.ensureQueryData(permissionsQueryOptions),
  component: () => <Outlet />,
});
```

```ts
// src/features/auth/api/login.ts
import { useMutation } from "@tanstack/react-query";
import { z } from "zod";

import type { components } from "@/api/generated/schema";
import { authApi } from "@/lib/api-client";
import { call } from "@/lib/api-error";
import { setAccessToken } from "@/lib/auth";

export const loginFormSchema = z.object({
  username: z.string().trim().min(1, "User name is required.").max(100),
  password: z.string().min(1, "Password is required.").max(100),
});
export type LoginFormValues = z.infer<typeof loginFormSchema>;
const toLoginRequest = (values: LoginFormValues): components["schemas"]["LoginReq"] => values;

// The API sets the refresh-token cookie; the access token stays in memory.
export function useLogin() {
  return useMutation({
    mutationFn: (values: LoginFormValues) => call(authApi.POST("/api/v1/auth/login", { body: toLoginRequest(values) })),
    onSuccess: (response) => setAccessToken(response.result?.token ?? null),
    meta: { handlesErrors: true },
  });
}
```

```tsx
// src/features/auth/components/login-form.tsx
import { zodResolver } from "@hookform/resolvers/zod";
import { useRouter } from "@tanstack/react-router";
import { Alert, Button, Form } from "antd";
import { useForm } from "react-hook-form";

import { TextField } from "@/components/ui/form-fields";
import { applyServerErrors } from "@/lib/form-errors";

import { loginFormSchema, useLogin, type LoginFormValues } from "../api/login";

type LoginFormProps = { redirectTo: string };

export function LoginForm({ redirectTo }: LoginFormProps) {
  const login = useLogin();
  const router = useRouter();
  const form = useForm<LoginFormValues>({
    resolver: zodResolver(loginFormSchema),
    defaultValues: { username: "", password: "" },
  });
  const serverError = form.formState.errors.root?.server?.message;

  const onSubmit = (values: LoginFormValues) =>
    login.mutate(values, {
      onSuccess: () => router.history.push(redirectTo),
      onError: (error) => applyServerErrors(error, form.setError),
    });

  return (
    <form onSubmit={form.handleSubmit(onSubmit)} noValidate>
      <Form layout="vertical" component={false}>
        <TextField control={form.control} name="username" label="User name" />
        <TextField control={form.control} name="password" label="Password" type="password" />
        {serverError && <Alert type="error" title={serverError} />}
        <Button type="primary" htmlType="submit" loading={login.isPending}>Sign in</Button>
      </Form>
    </form>
  );
}
```

**Why** the redirect is checked: `/login?redirect=//evil.example` must not send a user to another site after
sign-in (OWASP, Unvalidated Redirects and Forwards cheat sheet).
```tsx
// src/routes/login.tsx
import { createFileRoute } from "@tanstack/react-router";
import { z } from "zod";

import { LoginForm } from "@/features/auth/components/login-form";

// Only a path on this site: "//evil.example" or "https://..." would send the user elsewhere after sign-in.
const safeRedirect = z.string().regex(/^\/(?!\/)/).optional().catch(undefined);

export const Route = createFileRoute("/login")({
  validateSearch: z.object({ redirect: safeRedirect }),
  component: LoginPage,
});

function LoginPage() {
  const { redirect } = Route.useSearch();
  return (
    <main>
      <h1>Sign in</h1>
      <LoginForm redirectTo={redirect ?? "/products"} />
    </main>
  );
}
```

```tsx
// src/features/auth/auth.test.tsx
import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import * as apiState from "@/testing/handlers";
import { renderRoute } from "@/testing/test-utils";

test("AUTH-1: after a reload (no token in memory) the refresh cookie keeps the user signed in", async () => {
  renderRoute("/products", { token: null });

  expect(await screen.findByRole("link", { name: "P001" })).toBeInTheDocument();
  expect(apiState.refreshCalls).toBe(1);
});

test("AUTH-2: an expired token is refreshed once and every failed call is sent again", async () => {
  const { router } = renderRoute("/products", { token: "expired-token" });

  expect(await screen.findByRole("link", { name: "P001" })).toBeInTheDocument();
  await userEvent.click(screen.getByRole("link", { name: "P001" }));

  expect(await screen.findByLabelText("Name")).toHaveValue("Product 1");
  expect(router.state.location.pathname).toBe("/products/1");
  expect(apiState.refreshCalls).toBe(1); // the new token is reused; no second refresh
});

test("AUTH-3: without a valid refresh cookie the user goes to sign in, then back to the page", async () => {
  apiState.signOutEverywhere();
  const { router } = renderRoute("/products?page=2", { token: null });

  const user = userEvent.setup();
  await user.type(await screen.findByLabelText("User name"), "admin");
  await user.type(screen.getByLabelText("Password"), "secret");
  await user.click(screen.getByRole("button", { name: "Sign in" }));

  expect(await screen.findByRole("link", { name: "P011" })).toBeInTheDocument();
  expect(router.state.location.pathname).toBe("/products");
});

test("AUTH-4: wrong credentials show the message and keep the user on the sign-in page", async () => {
  apiState.signOutEverywhere();
  renderRoute("/login", { token: null });

  const user = userEvent.setup();
  await user.type(await screen.findByLabelText("User name"), "admin");
  await user.type(screen.getByLabelText("Password"), "wrong");
  await user.click(screen.getByRole("button", { name: "Sign in" }));

  expect(await screen.findByRole("alert")).toHaveTextContent("User name or password is incorrect.");
});

test("AUTH-5: a redirect to another site is ignored after sign-in", async () => {
  apiState.signOutEverywhere();
  const { router } = renderRoute("/login?redirect=//evil.example", { token: null });

  const user = userEvent.setup();
  await user.type(await screen.findByLabelText("User name"), "admin");
  await user.type(screen.getByLabelText("Password"), "secret");
  await user.click(screen.getByRole("button", { name: "Sign in" }));

  expect(await screen.findByRole("heading", { name: "Products" })).toBeInTheDocument();
  expect(router.state.location.pathname).toBe("/products");
});
```


## Done when
- [ ] No token in `localStorage`, `sessionStorage` or a readable cookie; the access token only in `src/lib/auth.ts`.
- [ ] Sign-in calls go through `authApi` (credentials included); data calls through `api`.
- [ ] Tests cover: reload with a valid cookie, an expired token (one refresh, calls resent), no cookie (to
      `/login` and back), wrong credentials, a redirect to another site.
