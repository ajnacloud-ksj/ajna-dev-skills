# Branding and honest states

Source: `@ajnacloud/ui` (`src/auth/README.md` sections `./branding` and `./capabilities`), and the
UI template's `src/components/empty-result.tsx`, `src/features/auth/*`.

## Organisation branding (`@ajnacloud/ui/branding`, 0.1.0-beta.39 and later)

**Version check first.** Read the `@ajnacloud/ui` version in `package.json`. `./branding`
needs 0.1.0-beta.39 and `./capabilities` needs 0.1.0-beta.19. The current template pins
0.1.0-beta.40, so it has both. On an older pin, keep the app's own code and ask the maintainers
to raise the pin. Do not raise it yourself.

**Use the module, do not copy it.** A change to the logo or the brand name (its size, its place,
a new page that shows it) uses `useOrgBrand()` and `BrandLogo`. Do not fetch the logo address
yourself, and do not write a hook that "follows the same rules": the library owns the rules.

One rule for every app: the organisation's logo and name, or the app's own brand. The module
names no app, no organisation, no host and no colour. The app gives its own name and mark.

```tsx
import { useQuery } from "@tanstack/react-query"
import {
  BrandLogo,
  cachedTenantConfig,
  fetchTenantConfig,
  tenantConfigQuery,
  tenantConfigState,
  useOrgBrand,
} from "@ajnacloud/ui/branding"

const APP = { name: "Example App", logoUrl: "/example-mark.png" }
const readConfig = (slug: string) => fetchTenantConfig("/api", slug)

function SidebarBrand({ tenant }: { tenant: string }) {
  const read = useQuery(tenantConfigQuery(tenant, readConfig))
  const { config, status: configStatus } = tenantConfigState({
    tenant,
    data: read.data,
    isError: read.isError,
    cached: cachedTenantConfig(tenant),
  })
  const { brand, status } = useOrgBrand({ app: APP, tenant, config, configStatus })
  if (status === "failed") return <p>The organisation's settings could not be read.</p>
  return (
    <div>
      <BrandLogo brand={brand} className="h-8 w-8 rounded-md" alt="" plate />
      <span>{brand?.name}</span>
      {brand?.poweredBy && <small>{brand.poweredBy}</small>}
    </div>
  )
}
```

The rules:

- The tenant config comes from the backend's public route
  `GET /v1/public/tenant/{slug}/config`.
- Only a logo from the platform makes an organisation brand. Then `brand.org` is true, the name
  is the organisation's `display_name`, and `brand.poweredBy` is the platform line
  (`POWERED_BY_LINE`, "Powered by Ajna"). The app does not change this line.
- With no platform logo, the brand is the app's own. `brand.poweredBy` is null.
- `safeLogoUrl` accepts only an `https://` address with a host. It refuses the page's own host
  and other unsafe forms. A refused logo writes one console warning and shows the app's brand.
- A failed read of the config is the `failed` state. `useOrgBrand` never gives the app's brand
  for a failed read. Show an error with a retry action.
- While `brand` is null, the page title shows only the app's own name.
- Size: `BrandLogo`'s `className` (required) sets the size and the corners of the logo and of
  everything that stands in its place (the placeholder, the initial, the fallback). For a wide
  logo, give a height and an automatic width, for example `className="h-10 w-auto max-w-40"`.
  `imageClassName` (default `object-contain`) is for the image only.
- `BrandLogo` shows `fallback` (the app's mark) when there is no organisation logo. Use
  `alt=""` when the name is next to the logo. Use `plate` on a dark surface.
- Allow the logo's host in the CSP `img-src`.
- The library needs `@tanstack/react-query` 5 (an optional peer) for `./branding`.

## Capabilities (`@ajnacloud/ui/capabilities`, 0.1.0-beta.19 and later)

The template does not import this module: it keeps its own `src/features/auth/capabilities.ts`
with the same two functions. Keep that file in a template app.

```ts
import { forbiddenMessage, hasCapability } from "@ajnacloud/ui/capabilities"

hasCapability(session.capabilities, "app.items.write")   // false for an absent set
forbiddenMessage(refusal.capability, { "app.items.write": "changing items" })
// "You don't have access to changing items. Ask an admin of your organisation if you need it."
```

- An absent capability list holds nothing. There is no default role.
- `forbiddenMessage` never shows server text. An unknown name gives "this action". The platform
  capabilities have fixed words. The app names only its own `app.*` capabilities.

## Honest states

A page that reads data has four states. Show each one in a different way.

```tsx
const { data, isPending, isError, error, refetch } = useOrdersQuery()

if (isPending) return <TableSkeleton />
if (isError)
  return (
    <Banner
      variant="destructive"
      description={error.message}
      action={<Button onClick={() => refetch()}>Try again</Button>}
    />
  )
if (data.length === 0)
  return (
    <EmptyResult
      icon={<PackageIcon />}
      title="No orders yet"
      description="Orders that you create show here."
      action={can(CAPABILITY.ordersWrite) ? <Button onClick={onCreate}>New order</Button> : undefined}
    />
  )
return <OrdersTable rows={data} />
```

The component names `TableSkeleton`, `OrdersTable` and `PackageIcon` are examples. `EmptyResult`
is the template's `src/components/empty-result.tsx`. Use the components of your app and of
`@ajnacloud/ui` (`Banner`, `Empty`, `Skeleton`, `Button`). `Banner` takes `variant` (`info`,
`success`, `warning`, `destructive`, `neutral`), `title`, `description`, `icon` and `action`.
The `ajna-ui-library` skill says where to read the props of each component.

Rules:

- A failed read is never "No orders yet". The backend answers a failure with an error status,
  and the hook is in its error state.
- A partial page is not the full list. Use `total` from the backend to page.
- A 403 `forbidden` is "no access", not an error to retry. `RequireCapability` shows it.
- A 503 `capabilities_unavailable` is temporary. Show "Try again".
- After a write, invalidate the list query. Do not change the cached list by hand.
- Show times in the person's local time. Read each API time with its offset. A time with no
  offset is UTC.
- A toast confirms a write. A toast is not the only place where an error shows.
