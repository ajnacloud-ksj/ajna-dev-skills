---
name: ajna-app-ui
description: Write and change the React UI of an Ajna app, from the Ajna UI template and the shared @ajnacloud/ui library. Covers the feature folder layout, the API client, sign-in and sign-out through the backend session, capability checks in the page, organisation branding, and honest loading, empty and error states. Use it when you add a page, a form, a list or an API call to an Ajna app UI, or when a page shows no data, signs out by itself, or loops on sign-in.
metadata:
  min_sdk: "8.3.0"
  ui_library: "@ajnacloud/ui 0.1.0-beta.39 or later for ./branding; 0.1.0-beta.16 or later for ./session"
  checked_sdk: "8.11.0"
---

# Ajna app UI

An Ajna app UI is a React 19 single-page app, built with Vite, TypeScript and Tailwind CSS. It
uses the shared component library `@ajnacloud/ui`, TanStack Query for server data, React Hook
Form with Yup for forms, and axios for the API.

The UI talks only to its own backend. The backend uses the `ajna-cloud` SDK. This skill applies
to backends on SDK 8.3.0 and later. See the `ajna-app-backend` skill for the backend.

The UI template is the reference shape. When this skill and the code of your app disagree,
trust the code.

## Ground rules

1. **The app has no sign-in page.** People sign in at the platform. The backend holds the
   session in cookies. The page never stores a token and never sends `Authorization`.
2. **Do not change the session module per app.** Use the shared session (`@ajnacloud/ui/session`,
   or the template's `src/lib/app-session`). Import it from one place only.
3. **Send `X-Tenant-ID` on each API call.** The template's API client adds it from the page
   host. The backend reads the organisation only from this header.
4. **Ask for capabilities, never for roles.** `useCan()(CAPABILITY.itemsWrite)`. No
   capabilities loaded means nothing is allowed.
5. **The page hides what the backend refuses. The backend decides.** Every write still needs
   the capability on the server.
6. **Never show "no data" for a failed read.** Loading, empty, error and "no access" are
   different states. Show each one.
7. **Never show server or exception text that you did not expect.** Show the fixed sentence for
   the status or the refusal code.
8. **Use npm only.** Before a pull request, run `npm run typecheck`, `npm run lint`,
   `npm test` and `npm run build`.
9. **Check session, CORS, sign-out and routing changes in a real browser** against the running
   app, with the console and the network panel open.

## App layout

```
src/
  main.tsx                 boots the session, then renders <App />
  app.tsx                  providers: query client, theme, AppSessionProvider
  routes.tsx               routes; <RequireSession> guards the app layout
  layouts/app-layout.tsx   sidebar, header, outlet
  lib/
    api.ts                 the one axios client (session interceptors, X-Tenant-ID, errors)
    api-base.ts            same-origin API base, ending at /v1
    tenant-host.ts         the organisation from the page host
    app-session/           the shared session module (do not edit per app)
  features/<name>/         api.ts, queries.ts, hooks.ts, types.ts, schema.ts, controls.ts
  features/auth/           capabilities.ts, use-can.ts, require-capability.tsx
  pages/<name>/            index.tsx (list), create.tsx, edit.tsx, view.tsx, form.tsx
  components/              shared components (empty-result.tsx, page-header.tsx, ...)
```

Naming, from the template's `AGENTS.md`:

- Files: kebab-case (`items-table.tsx`).
- Variables and functions: descriptive camelCase.
- Interfaces start with `I` (`IItem`). Types start with `T` (`TItemFormData`).
- Yup schemas: camelCase with a `Schema` suffix (`itemFormSchema`).

## Add a feature (the usual task)

Copy the pattern of `features/items` and `pages/items`:

1. `features/<name>/types.ts`: the interfaces of the API rows (`IOrder`) and the form type.
2. `features/<name>/api.ts`: one function for each backend call, with the shared `api` client.
   Paths are bare (`"/orders"`): the client base already ends at `/v1`.
3. `features/<name>/queries.ts`: query keys with `createQueryKeys`.
4. `features/<name>/hooks.ts`: `useQuery` and `useMutation` hooks. A mutation invalidates the
   list query (and the detail query) on success.
5. `features/<name>/schema.ts`: the Yup schema of the form.
6. `pages/<name>/`: the list, create, edit and view pages. Wrap a page that needs a capability
   in `<RequireCapability capability={...}>`.
7. Add the routes in `routes.tsx` and the navigation entry.
8. Add the capability name to `features/auth/capabilities.ts`, with the same name as the
   backend's `src/capabilities.py`.

```ts
// features/orders/api.ts
import { api } from "@/lib/api"
import type { IOrder } from "./types"

export async function listOrders(): Promise<IOrder[]> {
  const { data } = await api.get<{ success: boolean; data: IOrder[] }>("/orders")
  return data.data
}
```

```ts
// features/orders/hooks.ts
export function useCreateOrderMutation() {
  return useMutation({
    mutationFn: (payload: IOrderFormData) => createOrder(payload),
    onSuccess: (_data, _variables, _result, context) => {
      context.client.invalidateQueries({ queryKey: ordersQueries.all().queryKey })
    },
  })
}
```

Send numbers and booleans with their types. A form keeps text. Convert the values before the
call, as the template's `toApiPayload` does. Leave out empty optional fields. Do not send
`null` or `NaN`.

## Sign-in and sign-out, in short

```tsx
// src/main.tsx
await bootSession()                     // asks GET /v1/auth/me before React renders

// src/lib/api.ts (before the app's own response interceptors)
installSessionInterceptors(api)

// src/app.tsx
<AppSessionProvider idleMinutes={idleMinutes}>…</AppSessionProvider>

// src/routes.tsx
<RequireSession><AppLayout /></RequireSession>

// any component
const { user, logout } = useAppSession()
```

With `@ajnacloud/ui/session`, call `configureAppSession({...})` once in `main.tsx` before the
boot. Details: [references/session-and-api.md](references/session-and-api.md).

## Capabilities in the page

```tsx
import { useCan } from "@/features/auth/use-can"
import { CAPABILITY } from "@/features/auth/capabilities"

const can = useCan()
{can(CAPABILITY.itemsWrite) && <Button onClick={onCreate}>New item</Button>}
```

- `GET /v1/auth/me` with `X-Tenant-ID` gives `capabilities` for the organisation. The session
  store keeps them.
- `RequireCapability` mounts its children only when the person holds the capability. Else it
  shows "You don't have access to <what>." So a page that a person opens by its URL never
  fetches what the backend would refuse.
- `@ajnacloud/ui/capabilities` gives `hasCapability()` and `forbiddenMessage()`.

## Branding, in short

`@ajnacloud/ui/branding` gives the organisation's logo and name, or the app's own brand, by one
rule: `useOrgBrand()`, `BrandLogo`, and the tenant config read of
`GET /v1/public/tenant/{slug}/config`. Details:
[references/branding-and-states.md](references/branding-and-states.md).

## Loading, empty and error states, in short

| State | Show |
|---|---|
| Loading | A skeleton or the progress bar. Not an empty list |
| Empty (the read succeeded with 0 rows) | `EmptyResult` with a title and, with the capability, an action |
| Error (the read failed) | The error sentence and a "Try again" action |
| No access (403 `forbidden`) | "You don't have access to <what>." |

Details: [references/branding-and-states.md](references/branding-and-states.md).

## Commands

| Command | Does |
|---|---|
| `npm run dev` | Starts the Vite development server |
| `npm run typecheck` | Type-checks every project (`tsc -b`) |
| `npm run lint` | Runs ESLint |
| `npm test` | Runs the unit tests (Vitest) |
| `npm run build` | Type-checks and builds for production |
| `npm run format` | Formats the code with Prettier |

To run the whole app (backend, UI and your test data) on your computer, use the ibex CLI. See
`ibex --help` and `ibex more`. A later ibex release adds `ibex skills`, which installs the
ibex skill.

## What this skill does not cover

- The backend: see the `ajna-app-backend` skill.
- Tests in depth: see the `ajna-app-testing` skill.
- Pull request rules: see the `ajna-pull-requests` skill.
