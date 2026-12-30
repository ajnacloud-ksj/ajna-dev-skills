# SDK API: capabilities, roles, organisations and errors

Part of the [SDK API reference](sdk-api.md): `require`, `can`, `held`, `roles`, step-up,
`Registry`, the organisation of the request, responses, `CallerError` and the refusals.
Checked against SDK 8.12.1. "8.3.0" means: in SDK 8.3.0 and later. Do not read, search or
copy the installed SDK source. Read only the section that your task needs (grep its heading).

## Contents

- [2. Capabilities and roles](#2-capabilities-and-roles)
- [3. Organisation of the request](#3-organisation-of-the-request)
- [4. Responses and errors](#4-responses-and-errors)

---

## 2. Capabilities and roles

`from ajna_cloud import require, can, roles, Registry`

### `@require(capability)` (8.3.0)

Gates a handler on one capability. Write the name as a literal string. A refusal is 401
`sign_in_required` or `person_session_required`, 403 `forbidden` (with `"capability"`), 403
`reauth` or 503 `capabilities_unavailable`. The meanings are in
[errors.md](errors.md#refusals-that-the-sdk-answers-for-you).

```python
@require("app.orders.write")
def ship_order(event, context): ...
```

### `can(context, event, capability) -> bool` (8.3.0)

`False` when the person does not hold the capability. It raises only for a person refusal: no
person, a check that cannot run, or a held step-up capability with an old sign-in. The app then
answers 401, 403 or 503, as for `@require`, so your handler does not need to catch it.

```python
show_prices = can(context, event, "app.prices.read")
```

### `held(context) -> frozenset` (8.3.0)

`from ajna_cloud.capabilities import held`. Every capability of the person, for a check over
many names. Raises like `can` when there is no person or no list.

### `roles(context) -> tuple` (8.5.0)

The role names of the person, sorted. For display only. Never decide with it.

### Step-up

These capabilities need a recent sign-in: `members.invite`, `members.role.assign`,
`members.remove`, `members.suspend`, `settings.write`, `owners.manage`, `scope.delete`,
`roles.define`. The window is one hour by default. From 8.8.3 the platform can set it between
60 and 43200 seconds; a bad setting makes the check answer 503 `capabilities_unavailable`.

### `require_recent_sign_in(context, action, now=None, *, event=None, person_client=None) -> None` (8.3.0)

`from ajna_cloud.capabilities import require_recent_sign_in`. For an app action that needs a
recent sign-in but no capability check. Raises 403 `reauth` (naming `action`) when the sign-in
is missing or older than the window; 503 `capabilities_unavailable` when the window setting is
bad (8.8.3). Pass `event` when the request may have no organisation.

### `Registry()` (8.3.0)

| Method | Meaning |
|---|---|
| `registry.capability(name, label, *, tables=(), reads=())` | Declare `app.<name>` with a label. `tables`/`reads`: physical names that its handlers write/read |
| `registry.starter_role(name, *, base, capabilities)` | `base` is `viewer`, `member`, `admin` or `owner`; `capabilities` lists only declared `app.*` names |

A bad name, a missing label or a second declaration raises at import.

```python
registry = Registry()
registry.capability("app.orders.write", "Change orders", tables=["app_orders"])
registry.starter_role("order_editor", base="member", capabilities=["app.orders.write"])
```

### `base_capabilities(role) -> frozenset` (8.3.0)

`from ajna_cloud.capabilities import base_capabilities`. The capabilities of a base role.

---

## 3. Organisation of the request

`from ajna_cloud.request_tenant import tenant_of, request_tenant`

### `request_tenant(context) -> str` (8.3.0)

The organisation of `context["db"]`. Use it in a handler.

### `tenant_of(event) -> str` (8.3.0)

The organisation that `X-Tenant-ID` names.

Both raise the organisation refusals (`TENANT_REQUIRED`, `TENANT_INVALID`, `TENANT_MISMATCH`,
`TENANT_HOST_MISMATCH` and `DOORS_UNAVAILABLE`, the last two from 8.3.1), and the app answers
them. `request_tenant` answers 403 `TENANT_REQUIRED` when the client has no organisation. The
table of codes is in [errors.md](errors.md#refusals-that-the-sdk-answers-for-you).

---

## 4. Responses and errors

`from ajna_cloud.http import respond, error_response`

### `respond(status_code, body, is_base64=False, event=None, cookies=None) -> dict` (8.3.0)

`body`: a dict or list (sent as JSON), `None` (an empty body: use it with 204), or a string.
Always pass `event` (CORS headers).

```python
return respond(200, {"success": True, "data": rows}, event=event)
return respond(204, None, event=event)
```

### `error_response(status_code, message, exc=None, event=None, *, code=None) -> dict` (8.3.0; `code=` 8.8.0)

Sends `{"error": message}`, plus `"code"` only when you give `code`. Writes `exc` to the server
log. From 8.8.0 the body never holds the exception text. Below 8.8.0 it can add
`"detail": str(exc)`: if your app is older than the template, do not pass `exc`. The rule and
both examples are in [errors.md](errors.md#answer-an-error).

### `CallerError` (8.8.0)

`from ajna_cloud.errors import CallerError`. Subclass it for an error that the caller can
correct. Class fields: `status` (default 400), `code` (default `BAD_REQUEST`),
`default_message`. `body()` gives `{"code", "error"}`. Raise it only with your own text.

```python
class QuantityInvalid(CallerError):
    status, code = 400, "QUANTITY_INVALID"
    default_message = "The quantity must be a whole number above zero."
```

### `record_failed(index, record_id, exc) -> dict` (8.8.0)

`from ajna_cloud.http import record_failed`. The per-record error of a batch: a `CallerError`
keeps its text and code; any other exception becomes "This record could not be written." with
code `RECORD_FAILED`.

### Refusals that the app answers by itself (8.3.0)

403 `NOT_A_MEMBER`, 403 `MEMBERSHIP_SUSPENDED`, the capability refusals ([section 2](#2-capabilities-and-roles)) and the
organisation refusals ([section 3](#3-organisation-of-the-request)). They are not `Exception` subclasses, so an `except Exception`
does not turn them into a 500. See [errors.md](errors.md#refusals-that-the-sdk-answers-for-you).
