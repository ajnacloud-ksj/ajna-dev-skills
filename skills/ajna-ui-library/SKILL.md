---
name: ajna-ui-library
description: 'Use this whenever you pick, import, style or theme a component of @ajnacloud/ui. Signs: "@ajnacloud/ui" in package.json, imports such as "@ajnacloud/ui/button". Use it to build a table, a form field, a dialog or a layout from library parts. Use it for the Tailwind preset or styles.css and the props docs of your version. Use it to check that the library already has a control. Not for routes, the API client, the session or page states: use ajna-app-ui.'
metadata:
  checked_ui: "0.1.0-beta.40"
  min_sdk: "any"
---

# The @ajnacloud/ui library

`@ajnacloud/ui` is the shared React component library of Ajna apps. It is built on Base UI and
Tailwind CSS 3.4. It supports React 18.2 and later, and React 19.

This skill is short on purpose. The library has its own documentation for each component: the
props, the examples, the states and the accessibility notes. Read that documentation for the
version that your app uses. Do not guess props.

For the structure of the app (features, API client, session, capability checks, honest states),
see the `ajna-app-ui` skill. This skill is about the library only.

## Where to look

Read only the section in the row, not the whole file. Find it with `grep -n "<heading>" <file>`.

| Task | Read |
|---|---|
| The docs page and props of a component | [library documentation](#read-the-library-documentation-first) |
| Install, pin and import | [install and import](#install-and-import) |
| The Tailwind preset or `styles.css` | [styles](#styles-choose-one-setup) |
| Theming: tokens, status colours, dark mode | [the rules](#the-rules), rules 3 to 5 |
| Which component: data table, filters, pages, dialogs, forms | [which component](#which-component-for-which-job) |
| A copyable page block | [blocks](#blocks) |
| `session`, `capabilities`, `branding`, `people`, `account` entries | [modules](#sign-in-and-organisation-modules-what-an-app-uses) |
| People picker in a page | [`ajna-app-ui`](../ajna-app-ui/SKILL.md#pick-a-person-of-the-organisation) |
| Logo and brand name in a page | [`ajna-app-ui`](../ajna-app-ui/references/branding-and-states.md#organisation-branding-ajnaclouduibranding-010-beta39-and-later) |
| Loading, empty and error states | [`ajna-app-ui`](../ajna-app-ui/references/branding-and-states.md#honest-states) |

## Read the library documentation first

1. Find your version: the `@ajnacloud/ui` entry in the app's `package.json`.
2. Read the page of the component for that version. Each page has the usage, the examples and
   an "API reference" table of props.

| What | Where |
|---|---|
| One component page (Markdown) | `apps/docs/content/docs/components/<name>.mdx` in `ajnacloud-ksj/ui`, at tag `v<version>` |
| Installation, theming, icons, primitives | `apps/docs/content/docs/<page>.mdx` at the same tag |
| Copyable page blocks (source) | `apps/docs/blocks/<block>/` at the same tag |
| The prop types that your build uses | `node_modules/@ajnacloud/ui/dist/<entry>.d.ts` |

Example address of one page as plain text:
`https://raw.githubusercontent.com/ajnacloud-ksj/ui/v0.1.0-beta.40/apps/docs/content/docs/components/data-table.mdx`

The docs app also serves the same content for agents:

- `/llms.txt`: the list of pages, then the text of each page.
- `/llms-full.txt`: every page and every block in one file.
- `/llms.mdx/<slug>`: one page, for example `/llms.mdx/components/data-table`.

The library does not name a public address for the docs site yet. To use these files, run the
docs app from a clone of `ajnacloud-ksj/ui` (`pnpm install`, then `pnpm dev`) and open the
address that it prints. Until then, read the `.mdx` files at the tag.

The sign-in and organisation modules (`./session`, `./capabilities`, `./branding`, `./people`,
`./account`, `./domains`) have no docs pages. Their reference is
`packages/react/src/auth/README.md` at the tag, and the `.d.ts` files.

## Install and import

```bash
npm install @ajnacloud/ui
```

- Pin an exact version in `package.json` and in the lockfile, so that a new version never
  arrives by itself. The app template pins the npm version `"0.1.0-beta.40"`. If your app is
  older than the template, it can pin a release file address (`...ajnacloud-ui-0.1.0-beta.NN.tgz`).
  Keep the form that your app has.
- React and React DOM are peers. `axios` is an optional peer, only for the session interceptor.
  `@tanstack/react-query` 5 is an optional peer, only for `./branding`.

Import from the root or from one entry. The app template uses one entry for each component:

```tsx
import { Button } from "@ajnacloud/ui/button"
import { Field, FieldLabel, FieldError } from "@ajnacloud/ui/field"
import { cn } from "@ajnacloud/ui/utils"
```

The sign-in and organisation modules are only in their own entries (`@ajnacloud/ui/session`
and the others). They are not in the root entry.

## Styles: choose one setup

| Your app | Setup |
|---|---|
| Tailwind 3.4 (the app template) | The preset and the package content path. Do not import `styles.css` |
| No Tailwind, or Tailwind 4 | `import "@ajnacloud/ui/styles.css"` once, before your own styles |

Tailwind 3.4, in the Tailwind config. The template's file is `tailwind.config.js` (ES module:
use `import` and `export default`); a `.cjs` file uses `require` as below:

```js
const path = require("node:path")

module.exports = {
  presets: [require("@ajnacloud/ui/tailwind")],
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
    path.join(path.dirname(require.resolve("@ajnacloud/ui/tailwind")), "**/*.js"),
  ],
}
```

- You need both the preset and the content path. The preset gives the tokens and the
  utilities (`bg-ajna-primary`). The content path lets Tailwind find the classes of the
  components.
- Keep `@tailwind base`, `@tailwind components` and `@tailwind utilities` in your stylesheet.
  The library writes its theme defaults in `@tailwind base`.
- `@ajnacloud/ui/tokens.css` holds only the `--ajna-*` variables (`:root` and `:root.dark`).
  `styles.css` and the preset already include them.

Overlay setup, in your stylesheet (from the installation page):

```css
body { position: relative; }
.app-root { isolation: isolate; }
```

Wrap the app in `<div className="app-root">`. Mount one `<Toaster />` in the app.

## The rules

1. **Use a library component before you write your own.** Look in the table below and in the
   docs. Write a new control only when the library has none. Then build it from
   `@ajnacloud/ui/primitives/<name>` and `cn`.
2. **Accessibility comes from the components.** Most interactive components use Base UI for
   keyboard use, focus and roles. Keep that: do not put a click handler on a `div`, and do not
   replace the inner input of a control. Give each control a visible label (`FieldLabel` with
   `htmlFor`), or an `aria-label` when no label shows.
3. **Theme with tokens. Do not write fixed colours.** Use the token utilities (`bg-ajna-card`,
   `text-ajna-muted-foreground`, `bg-ajna-success-tint`) or `hsl(var(--ajna-<role>))` in CSS.
   Do not write `#hex`, `rgb()` or Tailwind palette colours such as `text-red-600`.
4. **Status colours are pairs.** Use the solid token for text and the `-tint` token for the
   surface (`success`, `info`, `warning`, `destructive-text`). Prefer `Badge`, `Banner` and
   `Toast`, which already use them.
5. **Dark mode is the `dark` class on `<html>`.** The library does not switch modes by itself.
   Override dark values under `:root.dark`.
6. **Show the states.** Each list and each read has a loading, an empty and an error state.
   The components do not fetch. Your page owns the data and passes the state in.
7. **Do not show server text.** When a component takes an error text (for example the
   `error` of the Collection Page block), pass a fixed sentence, not the server message.
8. **Pass dates as `YYYY-MM-DD` strings.** `DateInput` and the Filter Bar date filters use
   strings, and `null` for an empty value.

For an area with its own theme, set the tokens on that element and put the popups of that
area inside it (see the theming page, "Scoped themes and popups").

## Which component for which job

| Job | Use | Entry |
|---|---|---|
| A button, a group of buttons | `Button`, `ButtonGroup` | `button`, `button-group` |
| A form field: label, help, error | `Field`, `FieldLabel`, `FieldDescription`, `FieldError` | `field` |
| Text, long text, password | `Input`, `Textarea`, `PasswordInput` | `input`, `textarea`, `password-input` |
| A number, a date | `NumberInput`, `DateInput` | `number-input`, `date-input` |
| Pick one from a short list | `Select`, `RadioGroup` | `select`, `radio-group` |
| Pick from a long or searchable list | `Combobox` | `combobox` |
| On or off | `Switch`, `Checkbox`, `Toggle` | `switch`, `checkbox`, `toggle` |
| A one-time code | `InputOTP` parts | `input-otp` |
| A list of records with sort, select, columns | `DataTable`, `useDataTable` | `data-table` |
| A simple table | `Table` | `table` |
| Filters above a list | `FilterBar` | `filter-bar` |
| Search a list | `SearchInput` | `search-input` |
| Pages of a list | `Pagination` | `pagination` |
| Actions on selected rows | `ActionBar` | `action-bar` |
| No rows, no results | `Empty` parts, `EmptyResult` | `empty`, `empty-result` |
| Loading | `Skeleton`, `Spinner`, `Progress` | `skeleton`, `spinner`, `progress` |
| A short message after an action | `Toaster`, `toast` | `toast` |
| A message that stays on the page | `Banner` | `banner` |
| Confirm a change or a delete | `AlertDialog` parts | `alert-dialog` |
| A form or details over the page | `Dialog`, `Drawer` parts | `dialog`, `drawer` |
| The title and actions of a page | `PageHeader` | `page-header` |
| The app navigation | `Sidebar` parts | `sidebar` |
| Sections of one page | `Tabs` parts | `tabs` |
| A path back up | `Breadcrumb` parts | `breadcrumb` |
| A record's fields, read-only | `DescriptionList` parts | `description-list` |
| The history of a record | `ActivityLog` | `activity-log` |
| A status label | `Badge` | `badge` |
| A grouped area | `Card` parts | `card` |
| A menu of actions | `DropdownMenu` | `dropdown-menu` |
| Help on hover or focus | `Tooltip`, `Popover` | `tooltip`, `popover` |
| A QR code | `QrCode` | `qr-code` |
| Copy a value | `CopyButton` | `copy-button` |
| The commit that the UI was built from | `BuildInfo` | `build-info` |
| Choose a person of the organisation | `PersonPicker` | `people` |

Other entries: `accordion`, `avatar`, `collapsible`, `command`, `icon-stack`, `input-group`,
`kbd`, `label`, `menubar`, `navigation-menu`, `scroll-area`, `separator`, `slider`,
`toggle-group`, `ajna-logo`, `primitives`, `primitives/<name>` and `utils`. The `exports` map
of the library's `package.json` is the full list.

## Blocks

The docs have copyable blocks: App Shell, Page Shell, Collection Page (a table and a grid view
with loading, empty and error states), Create & Edit Form, View Switcher and Confirmation. Copy
the source into the app, then connect it to your routes and data. Blocks need the app's own
Tailwind build.

Do not copy the Login Page block into an Ajna app. An app has no sign-in page: people sign in
at the platform (see the `ajna-app-ui` skill).

## Sign-in and organisation modules: what an app uses

| Entry | In an app | What it gives |
|---|---|---|
| `session` | Yes, through the template's wiring. `src/lib/session-config.ts` calls `configureAppSession()` once before the boot. The template's own `src/lib/app-session/` uses the library for the door, the portal addresses and the API base. The rest of the app imports the session only from `@/lib/app-session` | The cookie session parts, the door resolver, `appApiBase` |
| `capabilities` | Not in the template, which has its own `src/features/auth/capabilities.ts`. Keep it | `hasCapability()` and `forbiddenMessage()`. An absent list holds nothing |
| `branding` | Yes, when the app's pin is 0.1.0-beta.39 or later (the template pins beta.40). Never copy its rules into the app | `useOrgBrand()`, `BrandLogo`, the tenant config read |
| `people` | Yes, when the app picks people | `PersonPicker` and `peopleApi({ apiBase, tenant })` on the app's `GET /v1/people`. Store the `sub`, never the name |
| `account` | Only some parts | `AccountScreen` with `accountApi({ apiBase, env })`. An app can show only some parts, for example `parts={{ profile: false, sessions: false, memberships: false }}` for the password and the authenticator |
| `domains` | Only when the backend serves it | `CustomDomainCard` on the app's `/v1/domain-requests`. Give `canRequest` only when the person holds `settings.write` |
| `members` | Read the note below | `MembersBlock`, `ScopedMembers`, `RoleBuilder` |
| `signin` | No | The platform's own sign-in screens |
| `org-settings` | No | The organisation settings screen of the Portal |

About `members`: the platform owns the members and their roles. These screens only show the
answers of the platform. `MembersBlock` calls the app's own `/v1/users` routes, and the
library marks it for replacement by `ScopedMembers`. Do not add a members screen to an app
unless its backend serves the routes that the screen calls. Do not write your own rules for
members or roles in the app.

For the session, capabilities and branding in an app, see the `ajna-app-ui` skill
(`references/session-and-api.md` and `references/branding-and-states.md`).

## What the library docs cover, and what they do not

The docs cover each component (usage, examples, states, props, accessibility notes),
installation, theming (tokens, dark mode, scoped themes, brand colours, sidebar colours),
icons, primitives and the blocks.

The docs do not cover the app rules: the `X-Tenant-ID` header, capability checks, the fixed
error sentences and the session. Those are in the `ajna-app-ui` skill.

When this skill and the library code disagree, trust the code of your library version.
