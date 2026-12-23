# Writing a frontend feature, step by step

How one feature is built: Products (list with paging, create, edit, approve). Every file below comes from a sample
project that passes the kit's `verify` line (`npm run lint && npm run typecheck && npm test -- --run && npm run build`)
with React 19.3.1, TanStack Router 1.171.0, TanStack Query 5.108.9,
Ant Design 6.7.4 and Zod 4.6.7. Shared code (`src/lib`, sign-in, providers, setup) is in
`.claude/references/frontend/react.md`. Each step says why, and where the practice comes from.

Order of work: **1 API layer -> 2 List page -> 3 Form -> 4 Create and edit -> 5 Actions -> 6 Tests.**

```text
src/features/products/
├── api/
│   ├── product-types.ts     types from the generated schema
│   ├── product-keys.ts      one key factory
│   ├── product-schema.ts    the form schema + typed mappers to the API request
│   ├── get-products.ts      queryOptions (list)
│   ├── get-product.ts       queryOptions (detail)
│   ├── create-product.ts    useCreateProduct
│   ├── update-product.ts    useUpdateProduct
│   └── approve-product.ts   useApproveProduct
├── components/
│   ├── product-form.tsx     fields only, shared by create and edit
│   ├── create-product.tsx   form + create mutation
│   ├── edit-product.tsx     form + update mutation
│   └── products-table.tsx   antd Table, links, actions
└── products.test.tsx
src/routes/_app/products/
├── index.tsx                list: URL search, loader, page
├── new.tsx                  create page
└── $productId.tsx           edit page: params, loader
```

## 1. API layer
Types come from the generated schema; nothing is typed by hand.
```ts
// src/features/products/api/product-types.ts
import type { components } from "@/api/generated/schema";

export type Product = components["schemas"]["ProductRes"];
export type ProductStatus = components["schemas"]["ProductStatus"];

export type ProductListSearch = {
  page: number;
  pageSize: number;
  keyword?: string;
  status?: ProductStatus;
};
```

**Why** one key factory, from generic to specific: one call can refresh every list (`lists()`), one list, or one
product, and no key is typed twice (TkDodo, Effective React Query Keys).
```ts
// src/features/products/api/product-keys.ts
import type { ProductListSearch } from "./product-types";

// Generic to specific, so one call can refresh every list, one list, or one product.
export const productKeys = {
  all: ["products"] as const,
  lists: () => [...productKeys.all, "list"] as const,
  list: (search: ProductListSearch) => [...productKeys.lists(), search] as const,
  details: () => [...productKeys.all, "detail"] as const,
  detail: (id: number) => [...productKeys.details(), id] as const,
};
```

**Why** `queryOptions` and no `useProducts` hook: the same object serves the component (`useSuspenseQuery`), the
route loader (`ensureQueryData`) and invalidation, with full type inference (TanStack Query docs, Query Options;
TkDodo, Creating Query Abstractions).
```ts
// src/features/products/api/get-products.ts
import { queryOptions } from "@tanstack/react-query";

import { api } from "@/lib/api-client";
import { call } from "@/lib/api-error";

import { productKeys } from "./product-keys";
import type { ProductListSearch } from "./product-types";

const getProducts = (search: ProductListSearch) =>
  call(
    api.GET("/api/v1/products", {
      // The API's list parameters (SearchReq): Start is the 1-based page.
      params: { query: { Start: search.page, Length: search.pageSize, Keyword: search.keyword, Status: search.status } },
    }),
  );

export const productsQueryOptions = (search: ProductListSearch) =>
  queryOptions({
    queryKey: productKeys.list(search),
    queryFn: () => getProducts(search),
  });
```

```ts
// src/features/products/api/get-product.ts
import { queryOptions } from "@tanstack/react-query";

import { api } from "@/lib/api-client";
import { call } from "@/lib/api-error";

import { productKeys } from "./product-keys";

const getProduct = (id: number) => call(api.GET("/api/v1/products/{id}", { params: { path: { id } } }));

export const productQueryOptions = (id: number) =>
  queryOptions({
    queryKey: productKeys.detail(id),
    queryFn: () => getProduct(id),
    select: (response) => response.result!, // never null when success is true
  });
```

## 2. List page
**Why** the list state is in the URL: refresh, back button and shared links keep the page and filters
(TanStack Router guide, Search Params; shadcn-admin). `.default()` makes a param optional when navigating,
`.catch()` turns a bad value into the default instead of an error page, `stripSearchParams` keeps defaults out of
the URL. The loader starts the request before the page renders, from the same `queryOptions` the page reads
(TanStack Router guide, External Data Loading).
```tsx
// src/routes/_app/products/index.tsx
import { useSuspenseQuery } from "@tanstack/react-query";
import { createFileRoute, Link, stripSearchParams } from "@tanstack/react-router";
import { z } from "zod";

import { productsQueryOptions } from "@/features/products/api/get-products";
import { ProductsTable } from "@/features/products/components/products-table";
import { messageFor } from "@/lib/error-messages";
import { Can } from "@/lib/permissions";

const DEFAULT_SEARCH = { page: 1, pageSize: 10 };

// List state lives in the URL. default(): optional when navigating; catch(): a bad value falls back.
const productSearchSchema = z.object({
  page: z.number().int().min(1).default(DEFAULT_SEARCH.page).catch(DEFAULT_SEARCH.page),
  pageSize: z.number().int().min(1).max(100).default(DEFAULT_SEARCH.pageSize).catch(DEFAULT_SEARCH.pageSize),
  keyword: z.string().trim().max(100).optional().catch(undefined),
  status: z.union([z.literal(1), z.literal(2), z.literal(3)]).optional().catch(undefined),
});

export const Route = createFileRoute("/_app/products/")({
  validateSearch: productSearchSchema,
  search: { middlewares: [stripSearchParams(DEFAULT_SEARCH)] }, // keeps ?page=1&pageSize=10 out of the URL
  loaderDeps: ({ search }) => search,
  loader: ({ context, deps }) => context.queryClient.ensureQueryData(productsQueryOptions(deps)),
  pendingComponent: () => <p role="status">Loading products...</p>,
  errorComponent: ({ error }) => <p role="alert">{messageFor(error)}</p>,
  component: ProductsPage,
});

function ProductsPage() {
  const search = Route.useSearch();
  const { data } = useSuspenseQuery(productsQueryOptions(search));

  return (
    <main>
      <h1>Products</h1>
      <Can permission="CreateProducts">
        <Link to="/products/new">New product</Link>
      </Can>
      <ProductsTable products={data.result ?? []} pagination={data.pagination} />
    </main>
  );
}
```

**Why** the table does not own the page number: antd `Table` reads it from the API's pagination and asks the router
to change the URL, so the URL stays the only source. The code cell is a real link: it opens in a new tab and works
from the keyboard; a row `onClick` that navigates does neither (Infisical frontend guidelines).
```tsx
// src/features/products/components/products-table.tsx
import { Link, useNavigate } from "@tanstack/react-router";
import { Button, Table, type TableProps } from "antd";

import type { components } from "@/api/generated/schema";
import { Can } from "@/lib/permissions";

import { useApproveProduct } from "../api/approve-product";
import type { Product } from "../api/product-types";

type ProductsTableProps = {
  products: Product[];
  pagination: components["schemas"]["PaginationRes"] | undefined;
};

export function ProductsTable({ products, pagination }: ProductsTableProps) {
  const approveProduct = useApproveProduct();
  const navigate = useNavigate({ from: "/products/" });

  const columns: TableProps<Product>["columns"] = [
    {
      title: "Code",
      dataIndex: "code",
      // A real link: opens in a new tab, works with the keyboard.
      render: (code: string, product) => (
        <Link to="/products/$productId" params={{ productId: product.id! }}>{code}</Link>
      ),
    },
    { title: "Name", dataIndex: "name" },
    { title: "Category", dataIndex: "categoryName" },
    {
      title: "Actions",
      key: "actions",
      render: (_, product) => (
        <Can permission="ApproveProducts" policy={product.status === 1}>
          <Button onClick={() => approveProduct.mutate(product.id!)} disabled={approveProduct.isPending}>
            Approve
          </Button>
        </Can>
      ),
    },
  ];

  return (
    <Table
      rowKey="id"
      columns={columns}
      dataSource={products}
      locale={{ emptyText: "No products found." }}
      // The page lives in the URL: the table only reads it and asks the router to change it.
      pagination={{
        current: pagination?.pageNumber ?? 1,
        pageSize: pagination?.pageSize ?? 10,
        total: pagination?.totalItems ?? 0,
        showTotal: (total) => `${total} products`,
        onChange: (page, pageSize) => void navigate({ search: (prev) => ({ ...prev, page, pageSize }) }),
      }}
    />
  );
}
```

## 3. Form
**Why** one schema with the API's limits: the user sees the error before the request, and the typed mapper fails
the build when the API request type changes (React Hook Form + Zod; the API's `[Required]`, `[MaxLength]`).
```ts
// src/features/products/api/product-schema.ts
import { z } from "zod";

import type { components } from "@/api/generated/schema";

// Same limits as CreateProductReq / UpdateProductReq on the API ([Required], [MaxLength], [Range]).
export const productFormSchema = z.object({
  code: z.string().trim().min(1, "Code is required.").max(50, "Code is at most 50 characters."),
  name: z.string().trim().min(1, "Name is required.").max(200, "Name is at most 200 characters."),
  categoryId: z.number({ error: "Choose a category." }).int().min(1, "Choose a category."),
  supplierId: z.number().int().nullable(),
});

export type ProductFormValues = z.infer<typeof productFormSchema>;

// Compile-time check: the form produces exactly what the API takes.
export const toCreateRequest = (values: ProductFormValues): components["schemas"]["CreateProductReq"] => values;
export const toUpdateRequest = (values: ProductFormValues): components["schemas"]["UpdateProductReq"] => values;
```

**Why** React Hook Form owns the values and antd only draws them: one form library, one schema, and server errors
(`applyServerErrors`) land on the same fields. The shared `TextField` and `SelectField` add the label, error text
and `aria-*` attributes once (`react.md`, "Shared form fields"). One fields component means create and edit cannot
drift apart; each container adds its own mutation.
```tsx
// src/features/products/components/product-form.tsx
import { zodResolver } from "@hookform/resolvers/zod";
import { Alert, Button, Form } from "antd";
import { useForm, type DefaultValues, type UseFormReturn } from "react-hook-form";

import { SelectField, TextField } from "@/components/ui/form-fields";

import { productFormSchema, type ProductFormValues } from "../api/product-schema";

const CATEGORY_OPTIONS = [
  { value: 1, label: "Hardware" },
  { value: 2, label: "Software" },
];

type ProductFormProps = {
  defaultValues: DefaultValues<ProductFormValues>;
  submitLabel: string;
  isPending: boolean;
  onSubmit: (values: ProductFormValues, form: UseFormReturn<ProductFormValues>) => void;
};

// The fields only. Create and edit wrap it with their own mutation.
export function ProductForm({ defaultValues, submitLabel, isPending, onSubmit }: ProductFormProps) {
  const form = useForm<ProductFormValues>({ resolver: zodResolver(productFormSchema), defaultValues });
  const serverError = form.formState.errors.root?.server?.message;

  return (
    <form onSubmit={form.handleSubmit((values) => onSubmit(values, form))} noValidate>
      {/* antd Form gives the layout; React Hook Form owns values and validation. */}
      <Form layout="vertical" component={false}>
        <TextField control={form.control} name="code" label="Code" />
        <TextField control={form.control} name="name" label="Name" />
        <SelectField control={form.control} name="categoryId" label="Category" options={CATEGORY_OPTIONS} />
        {serverError && <Alert type="error" title={serverError} />}
        <Button type="primary" htmlType="submit" loading={isPending}>{submitLabel}</Button>
      </Form>
    </form>
  );
}
```

## 4. Create and edit
**Why** cache logic in `useMutation`, UI reactions in `mutate`: invalidation always runs, even if the page
unmounts; the notification and navigation belong to the screen. `onSuccess` returns the invalidation promise so the
button stays loading until the list has reloaded. `mutate` over `mutateAsync`: errors are handled, never an
unhandled rejection (TkDodo, Mastering Mutations in React Query).
```ts
// src/features/products/api/create-product.ts
import { useMutation, useQueryClient } from "@tanstack/react-query";

import { api } from "@/lib/api-client";
import { call } from "@/lib/api-error";

import { productKeys } from "./product-keys";
import { toCreateRequest, type ProductFormValues } from "./product-schema";

export const useCreateProduct = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (values: ProductFormValues) => call(api.POST("/api/v1/products", { body: toCreateRequest(values) })),
    meta: { handlesErrors: true }, // the form shows the errors next to its fields
    // Returned, so the mutation stays pending until the lists have reloaded.
    onSuccess: () => queryClient.invalidateQueries({ queryKey: productKeys.lists() }),
  });
};
```

```ts
// src/features/products/api/update-product.ts
import { useMutation, useQueryClient } from "@tanstack/react-query";

import { api } from "@/lib/api-client";
import { call } from "@/lib/api-error";

import { productKeys } from "./product-keys";
import { toUpdateRequest, type ProductFormValues } from "./product-schema";

type UpdateProductVariables = { id: number; values: ProductFormValues };

export const useUpdateProduct = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, values }: UpdateProductVariables) =>
      call(api.PUT("/api/v1/products/{id}", { params: { path: { id } }, body: toUpdateRequest(values) })),
    meta: { handlesErrors: true },
    onSuccess: (_data, { id }) =>
      Promise.all([
        queryClient.invalidateQueries({ queryKey: productKeys.lists() }),
        queryClient.invalidateQueries({ queryKey: productKeys.detail(id) }),
      ]),
  });
};
```

**Why** no `categoryId` in the empty product: the select starts empty and the schema's message asks for a choice,
with no fake value such as `0`.
```tsx
// src/features/products/components/create-product.tsx
import { useNavigate } from "@tanstack/react-router";

import { applyServerErrors } from "@/lib/form-errors";
import { notify } from "@/lib/notify";

import { useCreateProduct } from "../api/create-product";
import { ProductForm } from "./product-form";

// No categoryId yet: the select starts empty and the schema asks the user to choose one.
const EMPTY_PRODUCT = { code: "", name: "", supplierId: null };

export function CreateProduct() {
  const createProduct = useCreateProduct();
  const navigate = useNavigate();

  return (
    <ProductForm
      defaultValues={EMPTY_PRODUCT}
      submitLabel="Create"
      isPending={createProduct.isPending}
      onSubmit={(values, form) =>
        // UI reactions belong here; cache logic stays in useCreateProduct.
        createProduct.mutate(values, {
          onSuccess: () => {
            notify.success("Product created.");
            void navigate({ to: "/products" });
          },
          onError: (error) =>
            applyServerErrors(error, form.setError, { "Product.Create.CodeAlreadyExisted": "code" }),
        })
      }
    />
  );
}
```

**Why** the edit form renders only after the product is loaded: `defaultValues` are read once, so the form must
start from real data, never from `undefined` patched later by an effect (TkDodo, React Query and Forms).
```tsx
// src/features/products/components/edit-product.tsx
import { useNavigate } from "@tanstack/react-router";

import { applyServerErrors } from "@/lib/form-errors";
import { notify } from "@/lib/notify";

import type { Product } from "../api/product-types";
import { useUpdateProduct } from "../api/update-product";
import { ProductForm } from "./product-form";

type EditProductProps = { product: Product };

// Rendered only once the product is loaded, so the form starts from real values.
export function EditProduct({ product }: EditProductProps) {
  const updateProduct = useUpdateProduct();
  const navigate = useNavigate();

  return (
    <ProductForm
      defaultValues={{
        code: product.code ?? "",
        name: product.name ?? "",
        categoryId: product.categoryId ?? Number.NaN,
        supplierId: product.supplierId ?? null,
      }}
      submitLabel="Save"
      isPending={updateProduct.isPending}
      onSubmit={(values, form) =>
        updateProduct.mutate(
          { id: product.id!, values },
          {
            onSuccess: () => {
              notify.success("Product saved.");
              void navigate({ to: "/products" });
            },
            onError: (error) =>
              applyServerErrors(error, form.setError, { "Product.Update.CodeAlreadyExisted": "code" }),
          },
        )
      }
    />
  );
}
```

```tsx
// src/routes/_app/products/new.tsx
import { createFileRoute } from "@tanstack/react-router";

import { CreateProduct } from "@/features/products/components/create-product";

export const Route = createFileRoute("/_app/products/new")({
  component: () => (
    <main>
      <h1>New product</h1>
      <CreateProduct />
    </main>
  ),
});
```

**Why** the id is parsed in the route: the page receives a number or the route shows its error component.
```tsx
// src/routes/_app/products/$productId.tsx
import { useSuspenseQuery } from "@tanstack/react-query";
import { createFileRoute } from "@tanstack/react-router";
import { z } from "zod";

import { productQueryOptions } from "@/features/products/api/get-product";
import { EditProduct } from "@/features/products/components/edit-product";
import { messageFor } from "@/lib/error-messages";

export const Route = createFileRoute("/_app/products/$productId")({
  params: { parse: ({ productId }) => ({ productId: z.coerce.number().int().min(1).parse(productId) }) },
  loader: ({ context, params }) => context.queryClient.ensureQueryData(productQueryOptions(params.productId)),
  pendingComponent: () => <p role="status">Loading product...</p>,
  errorComponent: ({ error }) => <p role="alert">{messageFor(error)}</p>,
  component: ProductPage,
});

function ProductPage() {
  const { productId } = Route.useParams();
  const { data: product } = useSuspenseQuery(productQueryOptions(productId));

  return (
    <main>
      <h1>Edit {product.code}</h1>
      <EditProduct product={product} />
    </main>
  );
}
```

## 5. Actions
**Why** errors go to the global handler: it shows each failure once, so a mutation without its own error display
adds nothing (TkDodo, React Query Error Handling; Infisical). The button is shown only when the user may approve
and the row is a draft; the API checks again.
```ts
// src/features/products/api/approve-product.ts
import { useMutation, useQueryClient } from "@tanstack/react-query";

import { api } from "@/lib/api-client";
import { call } from "@/lib/api-error";

import { productKeys } from "./product-keys";

export const useApproveProduct = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => call(api.PUT("/api/v1/products/{id}/approve", { params: { path: { id } } })),
    // Errors (InvalidStatusTransition, CannotApproveOwnProduct) go to the global toast.
    onSuccess: () => queryClient.invalidateQueries({ queryKey: productKeys.all }),
  });
};
```

## 6. Tests
**Why** the screens are tested through their real routes and the app's providers, with the network mocked by MSW:
the test exercises the URL, the loader, the cache and the form like a user does (Testing Library guiding
principle; bulletproof-react). Find by role and label, `findBy` for what appears after loading (Kent C. Dodds,
Common mistakes with React Testing Library). The handlers answer 401 without a valid token, like the API, so
sign-in is tested too (`react.md`, "Sign-in").
```ts
// src/testing/handlers.ts
import { http, HttpResponse } from "msw";

import type { components } from "@/api/generated/schema";

export const API = "http://api.test";
type ProductRes = components["schemas"]["ProductRes"];

// The same envelope the real API returns.
export const ok = <TResult,>(result: TResult, extra: object = {}) =>
  HttpResponse.json({ success: true, errorCode: null, validates: null, result, ...extra });
export const fail = (errorCode: string | null, validates: { key: string; errors: string[] }[] | null = null) =>
  HttpResponse.json({ success: false, errorCode, validates, result: null }, { status: 400 });

export const createProducts = (): ProductRes[] =>
  Array.from({ length: 12 }, (_, index) => ({
    id: index + 1,
    code: `P${String(index + 1).padStart(3, "0")}`,
    name: `Product ${index + 1}`,
    status: 1,
    categoryId: 1,
    categoryName: "Hardware",
    supplierId: null,
  }));

// A small in-memory API, reset after each test.
export const VALID_TOKEN = "valid-token";
export let products = createProducts();
export let hasRefreshCookie = true; // the HttpOnly cookie the browser would send
export let refreshCalls = 0;
export const resetApi = () => {
  products = createProducts();
  hasRefreshCookie = true;
  refreshCalls = 0;
};
export const signOutEverywhere = () => {
  hasRefreshCookie = false;
};

// Like the API: data endpoints answer 401 with an empty body unless the access token is valid.
const signedIn = (request: Request) => request.headers.get("Authorization") === `Bearer ${VALID_TOKEN}`;
const unauthorized = () => new HttpResponse(null, { status: 401 });

export const handlers = [
  http.post(`${API}/api/v1/auth/login`, async ({ request }) => {
    const body = (await request.json()) as { username: string; password: string };
    if (body.password !== "secret") return fail("Auth.Login.InvalidCredential");
    hasRefreshCookie = true;
    return ok({ token: VALID_TOKEN });
  }),
  http.put(`${API}/api/v1/auth/refresh`, () => {
    refreshCalls += 1;
    return hasRefreshCookie ? ok({ token: VALID_TOKEN }) : unauthorized();
  }),
  http.get(`${API}/api/v1/products`, ({ request }) => {
    if (!signedIn(request)) return unauthorized();
    const url = new URL(request.url);
    const start = Number(url.searchParams.get("Start") ?? 1);
    const length = Number(url.searchParams.get("Length") ?? 10);
    return ok(products.slice((start - 1) * length, start * length), {
      pagination: { pageNumber: start, pageSize: length, totalItems: products.length, totalPages: Math.ceil(products.length / length) },
    });
  }),
  http.get(`${API}/api/v1/products/:id`, ({ params, request }) => {
    if (!signedIn(request)) return unauthorized();
    const product = products.find((p) => p.id === Number(params.id));
    return product ? ok(product) : fail("Product.Get.ProductNotFound");
  }),
  http.post(`${API}/api/v1/products`, ({ request }) => (signedIn(request) ? ok("") : unauthorized())),
  http.put(`${API}/api/v1/products/:id`, async ({ params, request }) => {
    if (!signedIn(request)) return unauthorized();
    const body = (await request.json()) as Partial<ProductRes>;
    products = products.map((p) => (p.id === Number(params.id) ? { ...p, ...body } : p));
    return ok("");
  }),
  http.put(`${API}/api/v1/products/:id/approve`, ({ request }) => (signedIn(request) ? ok("") : unauthorized())),
];
```

```tsx
// src/features/products/products.test.tsx
import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http } from "msw";

import { API, fail } from "@/testing/handlers";
import { server } from "@/testing/setup";
import { chooseOption, renderRoute } from "@/testing/test-utils";

async function fillProduct(code: string, name: string) {
  const user = userEvent.setup();
  await user.clear(await screen.findByLabelText("Code")); // the route loads first: find*, not get*
  await user.type(screen.getByLabelText("Code"), code);
  await user.clear(screen.getByLabelText("Name"));
  await user.type(screen.getByLabelText("Name"), name);
  await chooseOption(user, "Category", "Hardware");
  return user;
}

test("AC-1: the list shows one page and paging goes through the URL", async () => {
  const { router } = renderRoute("/products?page=2");

  const table = await screen.findByRole("table");
  expect(within(table).getByRole("link", { name: "P011" })).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Page 2" })).toHaveAttribute("aria-current", "page");

  await userEvent.click(screen.getByRole("button", { name: "Previous Page" }));

  expect(await screen.findByRole("link", { name: "P001" })).toBeInTheDocument();
  expect(router.state.location.search).toEqual({}); // page 1 is the default, so it leaves the URL
});

test("AC-2: an invalid page in the URL falls back to page 1", async () => {
  renderRoute("/products?page=abc");
  expect(await screen.findByRole("link", { name: "P001" })).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Page 1" })).toHaveAttribute("aria-current", "page");
});

test("AC-3: a duplicate code shows its message on the Code field", async () => {
  server.use(http.post(`${API}/api/v1/products`, () => fail("Product.Create.CodeAlreadyExisted")));
  renderRoute("/products/new");

  const user = await fillProduct("P001", "Laptop");
  await user.click(screen.getByRole("button", { name: "Create" }));

  expect(await screen.findByText("This product code already exists.")).toBeInTheDocument();
  expect(screen.getByLabelText("Code")).toHaveAttribute("aria-invalid", "true");
});

test("AC-4: server validation errors land on their fields", async () => {
  server.use(
    http.post(`${API}/api/v1/products`, () => fail(null, [{ key: "Name", errors: ["Name is too long."] }])),
  );
  renderRoute("/products/new");

  const user = await fillProduct("P099", "x");
  await user.click(screen.getByRole("button", { name: "Create" }));

  expect(await screen.findByText("Name is too long.")).toBeInTheDocument();
  expect(screen.getByLabelText("Name")).toHaveAttribute("aria-invalid", "true");
});

test("AC-5: required fields are checked before any request", async () => {
  renderRoute("/products/new");
  await userEvent.click(await screen.findByRole("button", { name: "Create" }));

  expect(await screen.findByText("Code is required.")).toBeInTheDocument();
  expect(screen.getByText("Choose a category.")).toBeInTheDocument();
});

test("AC-6: editing starts from the saved product and returns to the refreshed list", async () => {
  const { router } = renderRoute("/products/3");

  expect(await screen.findByLabelText("Name")).toHaveValue("Product 3");
  const user = await fillProduct("P003", "Product 3 renamed");
  await user.click(screen.getByRole("button", { name: "Save" }));

  expect(await screen.findByRole("cell", { name: "Product 3 renamed" })).toBeInTheDocument();
  expect(router.state.location.pathname).toBe("/products");
});

test("AC-7: an unknown product shows the error instead of a form", async () => {
  renderRoute("/products/999");

  expect(await screen.findByRole("alert")).toBeInTheDocument();
  expect(screen.queryByLabelText("Code")).not.toBeInTheDocument();
});
```

## Done when
- [ ] Types from the generated schema; one key factory; `queryOptions` per read; one hook per write.
- [ ] List state in the URL with defaults and fallbacks; loader uses the same `queryOptions`; the table changes the
      URL, not local state.
- [ ] Rows open pages through links; actions hidden by `<Can>`.
- [ ] One schema with the API limits; fields from `form-fields.tsx`; one fields component for create and edit;
      edit renders after load.
- [ ] Mutations invalidate lists and the changed detail; UI reactions in `mutate`; submit `loading` while pending.
- [ ] Each error code the screen handles has a message in `error-messages.ts` and a test.
- [ ] `npm run lint && npm run typecheck && npm test -- --run && npm run build` pass.
