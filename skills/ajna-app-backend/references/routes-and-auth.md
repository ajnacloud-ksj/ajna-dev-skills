# Routes, sign-in, organisations and capabilities

Source: `ajna_cloud.routing`, `ajna_cloud.capabilities`, `ajna_cloud.request_tenant`,
`ajna_cloud.handlers.auth`, `ajna_cloud.handlers.me`, and the template's `src/app.py`,
`src/handlers/auth.py`, `src/capabilities.py`.

## The Router

```python
from ajna_cloud import Router

router = Router({
    ('GET',    '/v1/orders'):             orders.list_orders,
    ('POST',   '/v1/orders'):             orders.create_order,
    ('GET',    '/v1/orders/{order_id}'):  orders.get_order,
})
router.add('POST', '/v1/orders/export', exports.orders)   # add one route later
```

- Path parameters (`{order_id}`) arrive in `event["pathParameters"]`.
- Query parameters arrive in `event["queryStringParameters"]`.
- The body is `event["body"]` (a JSON string). Parse it with `json.loads` and answer 400 on bad
  JSON.

### The default gate

The Router wraps every route that is not public with a capability check. The default capability
is `scope.read`. So a handler that forgets its own check still needs a signed-in member of the
organisation.

A route is public when one of these is true:

- It is one of the SDK's public routes (`/health`, `/ready`, `/status`, `/v1/version`,
  `POST /v1/auth/logout`, `GET /v1/auth/config` and the sign-in routes of the SDK).
- Its path starts with `/v1/public/`.
- You list it in `Router(..., public_routes={("POST", "/v1/hooks/partner")})`.

A public route has no person. Do not read organisation data there with `context["db"]`.

`capability_policy={(METHOD, template): capability}` raises the gate of one route above
`scope.read`. The handler's own `@require` still applies.

## Sign-in routes: never write them by hand

The app has no sign-in page and no sign-in code. People sign in at the platform. The SDK gives
the routes:

```python
from ajna_cloud import make_auth_handlers, make_me_routes
from src.config.app_prefix import app_prefix

_auth = make_auth_handlers(app_prefix=app_prefix())
routes = _auth.auth_routes()                 # /v1/auth/me, logout, config, cookie session
me_routes = make_me_routes(app_name='{{app-name}}')   # /v1/me: profile, password, ...
```

Spread both maps into the Router (`**auth.routes, **auth.me_routes`). Do not copy single routes
out of them. A route that is missing from a hand-written list answers 404, and then sign-out
leaves the session valid.

To wrap one of these handlers, override its key after the spread.

`GET /v1/auth/me` answers the signed-in person and, for the request's organisation, the role
name and the capability list. The UI reads it.

## The people of the organisation

```python
from ajna_cloud.handlers.people import make_people_routes
routes = make_people_routes()      # GET /v1/people, needs scope.read
```

It answers `{people: [{sub, display_name, email?}]}`. The email is there only for a person who
holds `members.read`. Store a person by `sub` (an assignee, a filter). Never store the name or
the email as the key: a name can change, the `sub` does not.

## Organisations (tenants)

- The request names its organisation in the `X-Tenant-ID` header. `tenant_of(event)` reads it.
  Nothing else names the organisation: not the token, not the config, not a file key.
- Refusals from the header:

  | Code | Status | When |
  |---|---|---|
  | `TENANT_REQUIRED` | 400 | No header, at the first data call |
  | `TENANT_INVALID` | 400 | The value is not a valid name |
  | `TENANT_MISMATCH` | 400 | Two different header values |

- `context["db"]` is bound to that organisation and to the signed-in person. The data service
  checks the membership. A person with no role there gets 403 `NOT_A_MEMBER`. A suspended
  person gets 403 `MEMBERSHIP_SUSPENDED`.
- To know the organisation in a handler, read the client:

  ```python
  from ajna_cloud.request_tenant import request_tenant
  tenant_id = request_tenant(context)      # the tenant of context["db"]
  ```

- The members and their roles belong to the platform. The app does not add organisations,
  members or roles itself.

## Capabilities

A person holds a role in a scope (an organisation, or an app in an organisation). The data
service turns the role into a list of capabilities. Code asks for a capability. Code never
compares role names.

| Base role | Adds these capabilities |
|---|---|
| `viewer` | `scope.read` |
| `member` | `data.write` |
| `admin` | `members.read`, `members.invite`, `members.role.assign`, `members.remove`, `members.suspend`, `settings.write`, `audit.read`, `data.export`, `data.import`, `roles.define` |
| `owner` | `owners.manage`, `scope.delete` |

Each role holds all capabilities of the roles before it. An admin or owner also holds every app
capability.

### Check a capability

Gate a whole handler:

```python
from ajna_cloud import require

@require('app.orders.write')
def ship_order(event, context):
    ...
```

Check inside a handler (for example, to show or hide a part of the answer):

```python
from ajna_cloud import can

if can(context, event, 'app.orders.approve'):
    ...
```

The answers of a failed check:

| Status | Code | Meaning |
|---|---|---|
| 401 | `person_session_required` or `sign_in_required` | No signed-in person |
| 403 | `forbidden` (with `capability`) | The person does not hold the capability |
| 403 | `reauth` | A step-up capability, and the sign-in is too old |
| 503 | `capabilities_unavailable` | The access check could not run now. Never a guess |

These refusals derive from `BaseException`, not from `Exception`. So an `except Exception` in
your handler does not turn a 403 into a 500. Use `finally` for clean-up.

`roles(context)` gives the role names for display only. Never decide with it.

### Step-up capabilities

These capabilities need a recent sign-in: `members.invite`, `members.role.assign`,
`members.remove`, `members.suspend`, `settings.write`, `owners.manage`, `scope.delete` and
`roles.define`. The default window is one hour.

### Declare the app's capabilities

```python
# src/capabilities.py
from ajna_cloud import Registry

registry = Registry()

# The table is CLAIMED by this capability: data.write of a member does not change it.
registry.capability("app.items.write", "Change items", tables=["app_items"])

# A starter role: a base role plus app capabilities.
registry.starter_role("item_editor", base="member", capabilities=["app.items.write"])
```

- An app declares only `app.*` names. A name is lower-case dotted words.
- Each label must be text. Each capability is declared once.
- `tables=` names the physical tables that its handlers write. Use it when the generator cannot
  see the table in the code (for example, the CRUD factory writes it). `reads=` does the same
  for reads.
- A starter role lists only the added `app.*` capabilities. Its base role gives the rest.

`python -m ajna_cloud.capability_gen` reads the checks in the code and this registry, and writes
`capabilities.generated.json`. CI runs it with `--check`.

### A test against role-name decisions (SDK 8.6.0 and later)

```python
from pathlib import Path
from ajna_cloud.testing import role_name_hits

def test_no_code_decides_on_a_role_name():
    assert role_name_hits(Path(__file__).parents[1] / "src") == []
```
