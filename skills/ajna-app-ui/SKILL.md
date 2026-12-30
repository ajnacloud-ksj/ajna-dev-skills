---
name: ajna-app-ui
description: 'Use this whenever you change the structure of an Ajna app UI. Signs: a React app with "@ajnacloud/ui" in package.json and src/lib/app-session/. Use it to add a page, a form, a list, a navigation entry, an upload or an API call. Use it when a page shows no data, signs out by itself or loops on sign-in. It covers the layout, the API client, the session, capabilities, branding and page states. Not for one component, its props or its style: use ajna-ui-library.'
metadata:
  min_sdk: "8.3.0"
  ui_library: "@ajnacloud/ui 0.1.0-beta.39 or later for ./branding; 0.1.0-beta.12 or later for ./session"
  checked_sdk: "8.12.1"
---

# Ajna app UI

An Ajna app UI is a React 19 single-page app, built with Vite, TypeScript and Tailwind CSS. It
uses the shared component library `@ajnacloud/ui`, TanStack Query for server data, React Hook
Form with Yup for forms, and axios for the API.

The UI talks only to its own backend. The backend uses the `ajna-cloud` SDK. This skill applies
to backends on SDK 8.3.0 and later. See the `ajna-app-backend` skill for the backend.

This skill is about the structure of the app. For components (which one to use, imports,
styles, theme tokens, props), see the
[`ajna-ui-library` skill](../ajna-ui-library/SKILL.md).

The UI template is the reference shape. When this skill and the code of your app disagree,
trust your app's code. Do not read the backend SDK's source: the backend routes that the page
calls are in the `ajna-app-backend` skill. If a skill does not answer, ask the maintainers.

New words (organisation, door, capability, data branch and others) are in the
[glossary](../ajna-start-here/references/glossary.md).

## Where to look

Read only the section in the row, not the whole file. Find it with `grep -n "<heading>" <file>`.

| Task | Read |
|---|---|
| Versions of the SDK and the UI library | [step 0](#step-0-check-the-versions) |
| Add a page, a list, a form or a navigation entry | [add a feature](#add-a-feature-the-usual-task) |
| An API call, `X-Tenant-ID`, answer shapes | [session-and-api.md](references/session-and-api.md#the-api-client-srclibapits) |
| The sentence for a refusal code (401, 403, 503) | [error mapping](references/session-and-api.md#error-mapping) |
| A page with loading, empty, error and no-access states | [honest states](references/branding-and-states.md#honest-states) |
| Show or hide a control by capability | [capabilities](#capabilities-in-the-page) |
| Upload a photo or a file, then show it | [upload](references/files-upload.md#upload); [show](references/files-upload.md#show-the-file) |
| Upload CORS error on your computer | [ibex](references/files-upload.md#on-your-computer-ibex) |
| People picker | [pick a person](#pick-a-person-of-the-organisation) |
| Logo and brand name | [branding](references/branding-and-states.md#organisation-branding-ajnaclouduibranding-010-beta39-and-later) |
| Sign-in loops, or the page signs out by itself | [how sign-in works](references/session-and-api.md#how-sign-in-works) |
| A component, theming, a data table | [`ajna-ui-library`](../ajna-ui-library/SKILL.md#which-component-for-which-job) |
| Commands; UI tests | [commands](#commands); [ui-tests.md](../ajna-app-testing/references/ui-tests.md) |

## Step 0: check the versions

- Backend SDK: `grep BASE_IMAGE docker-compose.local.yml` (see the `ajna-start-here` skill).
- UI library: read the `@ajnacloud/ui` line in `package.json`. The template pins the npm
  version `"0.1.0-beta.40"`. If your app is older than the template, the line can be a release
  file address that ends in `ajnacloud-ui-0.1.0-beta.NN.tgz`.
- `@ajnacloud/ui/branding` needs 0.1.0-beta.39. On a pin that has it, use it: do not write
  your own copy of what it does. On an older pin, keep the template's own tenant config read
  and ask the maintainers to raise the pin. Do not raise it yourself.
- Capabilities: the template, also on beta.40, keeps its own `src/features/auth/capabilities.ts`
  (the `CAPABILITY` names and the "You don't have access to <what>" subjects). Add your names
  there. `@ajnacloud/ui/capabilities` (0.1.0-beta.19 and later) has the same two functions.

## Ground rules

1. **The app has no sign-in page.** People sign in at the platform. The backend holds the
   session in cookies. The page never stores a token and never sends `Authorization`.
2. **Keep the template's session wiring.** Keep `src/lib/app-session/` and import it only from
   `@/lib/app-session`. Do not edit it: its README says that it moves into a shared package.
   Keep `src/lib/session-config.ts` and its call in `main.tsx`: they give the deploy's settings
   to `@ajnacloud/ui/session`, which the session module uses to find the door.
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
  main.tsx                 configureSessionFromEnv(), then bootSession(), then renders <App />
  app.tsx                  providers: query client, theme, AppSessionProvider
  routes.tsx               routes; <RequireSession> guards the app layout
  layouts/app-layout.tsx   sidebar, header, outlet
  lib/
    api.ts                 the one axios client (session interceptors, X-Tenant-ID, errors)
    api-base.ts            same-origin API base, ending at /v1
    tenant-host.ts         the organisation from the page host
    session-config.ts      passes the build's VITE_* settings to @ajnacloud/ui/session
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

Copy the pattern of `src/features/items` and `src/pages/items`. The template's agent skills
(`.agents/skills/` in the UI repository) have the detailed conventions:

| Task | Template skill |
|---|---|
| A new entity, its API, queries, routes and navigation | `.agents/skills/create-feature` |
| A create or edit form, Yup validation, submission | `.agents/skills/create-form` |
| A reusable component, or the choice to reuse one | `.agents/skills/create-component` |
| Layout, spacing, tokens, visual polish | `.agents/skills/design-ui` |

1. `src/features/orders/types.ts`: the interfaces of the API rows (`IOrder`) and the form type
   (`IOrderFormData`).
2. `src/features/orders/api.ts`: one function for each backend call, with the shared `api`
   client. Paths are bare (`"/orders"`): the client base already ends at `/v1`.
3. `src/features/orders/queries.ts`: query keys with `createQueryKeys`.
4. `src/features/orders/hooks.ts`: `useQuery` and `useMutation` hooks. A mutation invalidates
   the list query (and the detail query) on success.
5. `src/features/orders/schema.ts`: the Yup schema of the form.
6. `src/pages/orders/`: `index.tsx` (list), `create.tsx`, `edit.tsx`, `view.tsx`, `form.tsx`.
7. `src/routes.tsx`: add an `orders` block next to the `items` block. Use `lazyPage(...)` for a
   page that needs only `scope.read`, and `guardedPage(CAPABILITY.ordersWrite, ...)` for a page
   that needs a capability.
8. `src/lib/app-navigation.ts`: add an item to a group of `NAVIGATION`
   (`{ label, path, icon, keywords, capability? }`). With `capability`, the item shows only to a
   person who holds it.
9. `src/features/auth/capabilities.ts`: add the name to `CAPABILITY` (the same name as the
   backend's `src/capabilities.py`), and a subject to `CAPABILITY_SUBJECT` for the "You don't
   have access to <what>" sentence.

```ts
// src/features/orders/api.ts
import { api } from "@/lib/api"
import type { IOrder, IOrderFormData } from "./types"

export async function listOrders(): Promise<IOrder[]> {
  const { data } = await api.get<{ success: boolean; data: IOrder[] }>("/orders")
  return data.data
}

export async function createOrder(payload: IOrderFormData): Promise<IOrder> {
  const { data } = await api.post<{ success: boolean; data: IOrder }>("/orders", payload)
  return data.data
}
```

```ts
// src/features/orders/queries.ts
import { createQueryKeys } from "@lukemorales/query-key-factory"
import { listOrders } from "./api"

export const ordersQueries = createQueryKeys("orders", {
  all: () => ({ queryKey: ["all"], queryFn: listOrders }),
})
```

```ts
// src/features/orders/hooks.ts
import { useMutation, useQuery } from "@tanstack/react-query"
import { createOrder } from "./api"
import { ordersQueries } from "./queries"
import type { IOrderFormData } from "./types"

export function useOrdersQuery() {
  return useQuery({ ...ordersQueries.all() })
}

export function useCreateOrderMutation() {
  return useMutation({
    mutationFn: (payload: IOrderFormData) => createOrder(payload),
    onSuccess: (_data, _variables, _result, context) => {
      context.client.invalidateQueries({ queryKey: ordersQueries.all().queryKey })
    },
  })
}
```

Check the answer shape of each backend route. The SDK CRUD list answers `{success, data, ...}`.
Some routes answer the row directly: the template's `unwrap()` in `features/items/api.ts`
accepts both.

Send numbers and booleans with their types. A form keeps text. Convert the values before the
call, as the template's `toApiPayload` does. Leave out empty optional fields. Do not send
`null` or `NaN`.

## Upload a photo or a file

The backend gives a short-lived upload address, and the browser sends the file there with plain
`fetch`. The steps and the code are in [references/files-upload.md](references/files-upload.md).

## Sign-in and sign-out, in short

The template wires the session in these places. Keep them as they are.

```tsx
// src/main.tsx, before React renders
configureSessionFromEnv(import.meta.env)   // src/lib/session-config.ts
await bootSession()                        // from @/lib/app-session: loads the door, asks GET /v1/auth/me

// src/lib/api.ts (before the app's own response interceptors)
installSessionInterceptors(api)

// src/app.tsx
<AppSessionProvider idleMinutes={idleMinutes}>…</AppSessionProvider>

// src/routes.tsx
<RequireSession><AppLayout /></RequireSession>

// any component
const { user, logout } = useAppSession()
```

Details: [references/session-and-api.md](references/session-and-api.md).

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
  fetches what the backend refuses.
- The template's `src/features/auth/capabilities.ts` gives `forbiddenMessage()` for that sentence.

## Pick a person of the organisation

Use `PersonPicker` from `@ajnacloud/ui/people` (0.1.0-beta.39 and later). Do not build a picker
of your own on a people query: the library already shows the loading, failed, empty and "person
no longer listed" states, and it gives back only the person's `sub`.

```tsx
import { PersonPicker, peopleApi } from "@ajnacloud/ui/people"
import { currentTenantSlug } from "@/lib/tenant-host"

// apiBase: the app's API base WITHOUT /v1 (the library calls `${apiBase}/v1/people`).
const people = peopleApi({ apiBase: "/api", tenant: currentTenantSlug() ?? "" })

<PersonPicker
  api={people}
  value={form.caretaker_sub ?? null}      // a sub, or null
  onChange={(sub) => setValue("caretaker_sub", sub)}
  label="Caretaker"
  noneLabel="Unassigned"                  // omit it when a person must be chosen
/>
```

- Props: `api`, `value`, `onChange`, `label`, and optional `noneLabel`, `disabled`, `testId`.
- Store the `sub` in an optional field of your table. Never store the name or the email: they
  change. To show a name, read `GET /v1/people` and look the `sub` up (`personText(person)`
  gives the picker's own text).
- The backend serves `GET /v1/people` (`make_people_routes()`, `scope.read`); the template has it.

## Branding, in short

`@ajnacloud/ui/branding` gives the organisation's logo and name, or the app's own brand, by one
rule: `useOrgBrand()`, `BrandLogo`, and the tenant config read of
`GET /v1/public/tenant/{slug}/config`. For any change to the logo or the brand name (size,
place, a new page that shows it), use these two. Do not fetch the logo address yourself and do
not copy their rules into the app: the rules (which logo counts, the fallback, the "Powered by"
line) change in the library, and a copy goes stale. The size comes from `BrandLogo`'s
`className`. Details:
[references/branding-and-states.md](references/branding-and-states.md).

## Loading, empty and error states, in short

| State | Show |
|---|---|
| Loading (`isPending`) | A skeleton or the progress bar. Not an empty list |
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
`ibex --help` and `ibex more`. `ibex skills` (ibex 0.17.0 and later) writes these skills into
the app's folder.

## What this skill does not cover

- Library components, styles and theming: see the
  [`ajna-ui-library` skill](../ajna-ui-library/SKILL.md).
- The backend: see the `ajna-app-backend` skill.
- Tests in depth: see the `ajna-app-testing` skill.
- Pull request rules: see the `ajna-pull-requests` skill.
