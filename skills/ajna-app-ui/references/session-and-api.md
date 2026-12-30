# Session and API client

Source: the UI template's `src/main.tsx`, `src/lib/session-config.ts`, `src/lib/api.ts`,
`src/lib/api-base.ts`, `src/lib/tenant-host.ts`, `src/lib/app-session/index.ts` and
`src/lib/app-session/README.md`, and `@ajnacloud/ui` (`src/auth/README.md`).

## Where the session code lives

The template uses two parts together:

- **`src/lib/app-session/`**, the app's session module: boot, sign-in, refresh, sign-out, the
  route guard, the axios interceptor, the named refusals (`parseRefusal`, `ReauthPrompt`, the
  refusal sentences) and the idle timeout. The rest of the app imports it only from
  `@/lib/app-session`. Its README says: do not edit it per app, because it moves into a shared
  package.
- **`@ajnacloud/ui/session`**, the library session. The template's module uses it to find the
  door of the page host (`loadDoor`, `isBareAppHost`), for the portal addresses
  (`resolvePortalUrl`, `portalSignOutUrl`) and for the API base (`appApiBase`, through
  `src/lib/api-base.ts`).

A test in the template (`src/lib/sign-in-guard.test.ts`) fails when session logic
(`/auth/oidc`, `__Host-ajna_csrf`, `X-Ajna-Session`, `X-Ajna-CSRF`) is outside the session
module, or when a file of the module imports app code.

### `configureSessionFromEnv`: the build's settings

A prebuilt package cannot read the app's `import.meta.env`. So `src/main.tsx` passes the values
once, before the boot:

```ts
// src/main.tsx
configureSessionFromEnv(import.meta.env)   // src/lib/session-config.ts
await bootSession()                        // from @/lib/app-session
```

`src/lib/session-config.ts` calls `configureAppSession` of `@ajnacloud/ui/session` with four
values:

| Setting | From | Use |
|---|---|---|
| `apiUrl` | `VITE_API_URL`, else `VITE_API_BASE` | The API host |
| `portalOrgHost` | `VITE_PORTAL_ORG_HOST` | A pinned portal host |
| `cockpitApiUrl` | `VITE_COCKPIT_API_URL` (the deploy sets it) | Where the page asks which door its host serves. The organisation, the API base and the portal come from that answer |
| `fallbackPortalHost` | the constant `FALLBACK_PORTAL_HOST` | The portal of a page with no door and no pinned portal (local work, the bare app host) |

An invalid value throws at start, because it is a wiring fault. The deploy gives the `VITE_*`
values. Keep this file and its call as the template has them.

## How sign-in works

1. **Boot.** `bootSession()` runs in `main.tsx` before React renders. It removes tokens that
   older bundles kept in the browser and loads the door of this host. Then it asks `GET /v1/auth/me` who is signed in. A 401
   gets one `POST /v1/auth/oidc/refresh` and one more `/auth/me`. The user stays in memory only.
2. **Signed out.** `RequireSession` sends the page to `GET /v1/auth/oidc/start?return=<path>`.
   There is no landing page and no sign-in button.
3. **Loop guard.** The page does not start the sign-in again by itself after a callback error
   (`?auth_error=...`), a 403 from `/auth/me` (for example `NOT_A_MEMBER`), a 503
   `capabilities_unavailable`, a backend that does not answer, or two automatic starts in 10
   minutes. It shows one line of text and a "Try again" button.
4. **API calls.** `installSessionInterceptors(api)` sends the cookies and
   `X-Ajna-Session: cookie` on each call. A write also sends `X-Ajna-CSRF` (double submit of the
   `__Host-ajna_csrf` cookie). Without it, the backend answers 403. A 401 gets one refresh and
   one replay of the call.
5. **Sign-out.** `signOut()` or `useAppSession().logout` runs the `onSignOut` clean-ups (for
   example, clear the query cache), then `POST /v1/auth/logout`, then goes to the answer's
   `next` or to the portal. Other open tabs of the app sign out too.
6. **Idle timeout.** `AppSessionProvider` takes `idleMinutes` (from the organisation config). A
   refresh never revives a session that ended for idle time.

### Backend routes that the session uses

All of them come from the SDK. The app does not write them.

| Route | Method | Use |
|---|---|---|
| `/v1/auth/oidc/start?return=…` | GET | Top-level navigation to start the sign-in |
| `/v1/auth/oidc/callback` | GET | The backend sets the cookies. The page never calls it |
| `/v1/auth/oidc/refresh` | POST | Renews the cookie session |
| `/v1/auth/me` | GET | `user_id`, `email`, `tenant_id`, `role_name`, `capabilities` |
| `/v1/auth/logout` | POST | Clears the session on this browser. Can answer `next` |
| `/v1/auth/config` | GET | Public config |

The session cookies are host-only. So every API call must go to the same origin as the page.

## The API client: `src/lib/api.ts`

```ts
import axios from "axios"
import { appApiBase } from "@/lib/api-base"
import { installSessionInterceptors, parseRefusal } from "@/lib/app-session"
import { currentTenantSlug } from "@/lib/tenant-host"

const API_HOST = import.meta.env.VITE_API_URL || import.meta.env.VITE_API_BASE
if (!API_HOST) {
  throw new Error("VITE_API_URL (or VITE_API_BASE) environment variable is missing!")
}

export const api = axios.create({ baseURL: appApiBase(String(API_HOST), window.location.origin) })

installSessionInterceptors(api)             // first: it must see a 401 first

api.interceptors.request.use((config) => {
  const tenant = currentTenantSlug()
  if (tenant) config.headers["X-Tenant-ID"] = tenant
  return config
})
```

- `appApiBase` gives a same-origin path when the page is served by the app itself, and ends it
  with exactly one `/v1`. So the feature code uses bare paths (`"/items"`).
- A missing `VITE_API_URL` stops the app at start. It is not a silent default.
- Make one client only. Do not call `fetch` or a second axios instance for the app's API.

### The organisation from the host

- The app answers on the bare app host and on organisation doors `<tenant>.<app host>`.
- `currentTenantSlug()` returns the organisation of a door, exactly as the host spells it. On
  the bare app host it returns nothing.
- The backend reads the organisation only from `X-Tenant-ID`. With no header, a data call
  answers 400 `TENANT_REQUIRED`.
- In local work, `<tenant>.<app>.localhost` is a door.

### Error mapping

The template's response interceptor turns each failure into an `Error` with a sentence for the
person:

1. A named refusal (`parseRefusal`): 403 `forbidden` gives "You don't have access to <what>".
   403 `reauth` opens the "Sign in again" prompt. 403 `NOT_A_MEMBER`, the tenant codes and 503
   `capabilities_unavailable` have their own sentences.
2. Else the server's `error` or `detail` text. **The template shows this text unchecked.** On
   a backend below SDK 8.8.0, `detail` can be exception text (see the `ajna-app-backend`
   skill, errors). Map the codes that you know (`code` in the body) to your own fixed
   sentences, and do not show `detail`.
3. Else a fixed sentence for the status (400, 401, 403, 404, 409, 422, 429, 500, 502, 503).

The hooks and pages show `error.message`. They do not parse responses again.
