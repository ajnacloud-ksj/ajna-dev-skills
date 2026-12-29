---
name: ajna-app-backend
description: Write and change the Python backend of an Ajna app with the ajna-cloud SDK. Covers the app layout, routes and sign-in, organisations (tenants) as the app sees them, IbexDB reads and writes, capabilities and roles, secrets and config, files, mail and notifications, scheduled jobs, errors and field migrations. Use it when you add an endpoint, a table, a field, a job or a permission check to an Ajna app backend, or when a write does not persist, a page shows no data, or a request answers 401, 403 or 503.
metadata:
  min_sdk: "8.3.0"
  checked_sdk: "8.11.0"
---

# Ajna app backend

An Ajna app backend is a Python 3.12 service. It uses the `ajna-cloud` SDK (import name
`ajna_cloud`). The SDK gives the router, the sign-in routes, the data client for IbexDB, the
capability checks, secrets, files, notifications and scheduled jobs. The app adds its own
tables, handlers and capabilities.

This skill applies to SDK 8.3.0 and later. It was checked against SDK 8.11.0. Some parts need a
later version. Each reference file names that version where it applies.

The app template is the reference shape. When this skill and the code of your app disagree,
trust the code, and read the SDK function that you call.

## Ground rules

1. **Never install `ajna-cloud` from public PyPI.** The package is private. A package with the
   same name on pypi.org is not the SDK. The app gets the SDK from its base image. Do not add
   `ajna-cloud` to `requirements.txt`.
2. **The app has no sign-in code.** People sign in at the platform. Spread the SDK route maps
   (`auth_routes()` and `make_me_routes`) into the router. Never write these routes by hand.
3. **Decide with capabilities, never with role names.** Use `@require("<capability>")` or
   `can(context, event, "<capability>")`. A role name is display text only.
4. **Use `context["db"]` in a request.** It is the data client of the signed-in person in the
   request's organisation. Do not make your own client with a key. The SDK sends no keys.
5. **Check `success` on every data answer.** `db.query`, `db.write`, `db.update` and the other
   calls return `{"success": false, ...}` on a failure. They do not raise. An unchecked failure
   looks like an empty list.
6. **One write call for many rows.** Each write call makes one new table snapshot. Collect the
   rows and write them in one call. Never write one row per loop pass.
7. **`write` appends. It never merges.** To change fields of a row, use `db.update` with
   filters. To insert or merge by id, use `db.upsert` with an `id` filter.
8. **Never put an exception text in a response.** Use `error_response(...)`: it logs the
   detail and sends a fixed sentence.
9. **Declare what runs without a person.** A scheduled job or the seed acts as a service user.
   Declare the service user, its tables and its jobs in `ajna.manifest.json`.
10. **Keep secrets out of code, rows, logs and responses.** Read them with `get_secret(name)`.

## App layout

The backend template has this layout (`{{app-name}}` is your app's name):

```
ajna.manifest.json         service users, their tables and ops, declared jobs
capabilities.generated.json  the capability menu (generated, checked in CI)
src/
  app.py                   the Router and create_lambda_app (the entry point)
  capabilities.py          app capability labels and starter roles (Registry)
  seed.py                  default rows for each new organisation (idempotent)
  config/
    settings.py            app settings (BaseConfig / BaseSettings)
    tables.py              table names: TABLE_PREFIX = "app_", physical names
    service_users.py       names of the declared service users
    app_prefix.py          reads APP_PREFIX (set by the platform)
  handlers/                one module for each area (items.py is the example entity)
  schemas/<table>.json     one table file for each table ("fields": {...})
  schemas/migrations/      field migrations and schema-gate plans
tests/                     pytest; conftest.py has FakeIbexDB, ctx() and event()
```

Details: [references/app-structure.md](references/app-structure.md).

## Add an entity (the usual task)

Rename the template's `items` example, or copy its pattern. Do these steps in this order:

1. Add the table file `src/schemas/<name>.json`. Each field has a `type`. The SDK discovers
   the table from the file name and creates it at db-setup.
2. Add the physical name in `src/config/tables.py`: `ORDER_TABLE = physical("orders")` gives
   `app_orders`.
3. Declare the write capability in `src/capabilities.py`:

   ```python
   registry.capability("app.orders.write", "Change orders", tables=["app_orders"])
   ```

   `tables=` holds the PHYSICAL name (`app_orders`, not `orders`).
4. Write the handlers. For plain CRUD, use the SDK factory, as the template does:

   ```python
   from ajna_cloud import make_crud_handlers, require

   _crud = make_crud_handlers(table_prefix=TABLE_PREFIX, schemas={ORDERS: _ORDER_SCHEMA})

   list_orders  = require("scope.read")(_crud.list(ORDERS))
   get_order    = require("scope.read")(_crud.get(ORDERS, id_param="order_id"))
   create_order = require("app.orders.write")(_crud.create(ORDERS))
   update_order = require("app.orders.write")(_crud.update(ORDERS, id_param="order_id"))
   delete_order = require("app.orders.write")(_crud.delete(ORDERS, id_param="order_id"))
   ```

   Put `"write_capability": "app.orders.write"` in the schema dict that you give to
   `make_crud_handlers`, so that the CRUD checks the same capability on each write.
5. Add the routes to the `Router` in `src/app.py`.
6. Regenerate the capability menu:

   ```bash
   python -m ajna_cloud.capability_gen src --table-prefix app_ --schemas src/schemas \
       --out capabilities.generated.json
   ```

   CI runs the same command with `--check`. It fails on a check with no label, a label with no
   check, or a stale file.
7. Write tests first. See the `ajna-app-testing` skill.

## Routes and sign-in, in short

```python
from ajna_cloud import create_lambda_app, Router
from ajna_cloud.app import make_tenant_db_factory

router = Router({
    ('GET',  '/health'):            health.check,
    ('GET',  '/v1/public/tenant/{slug}/config'): _tenant_config.get_config,
    **auth.routes,                 # make_auth_handlers(app_prefix=...).auth_routes()
    **auth.me_routes,              # make_me_routes(app_name=...)
    ('GET',  '/v1/orders'):         orders.list_orders,
    ('POST', '/v1/orders'):         orders.create_order,
})

lambda_handler = create_lambda_app(
    router=router, settings=settings, schema_dir=SCHEMA_DIR,
    service_name='{{app-name}}', db_factory=make_tenant_db_factory(settings),
    db_admin=_db_admin,
)
```

- Every route that is not public needs a signed-in member with `scope.read`. The Router adds
  this check by default, also when a handler forgets its own check.
- A path that starts with `/v1/public/` is public. It has no session.
- A handler is `def handler(event, context) -> dict`. Answer with
  `respond(status, body, event=event)`. Always pass `event`, for the CORS headers.

Details: [references/routes-and-auth.md](references/routes-and-auth.md).

## Organisations (tenants) as the app sees them

- One deployed app serves many organisations. The SDK calls an organisation a tenant.
- The request names its organisation in the `X-Tenant-ID` header. The UI sends it. The SDK
  reads only this header (`tenant_of(event)`), never the token or the config.
- `make_tenant_db_factory(settings)` builds `context["db"]` for that organisation and that
  person. The data service checks that the person is a member. A person who is not a member
  gets 403 `NOT_A_MEMBER`. Your handler does not see the request.
- No header: the first data call answers 400 `TENANT_REQUIRED`.
- Never take an organisation id from the request body or a query parameter to read data.

## Reading and writing data, in short

```python
from ajna_cloud.filters import eq, in_

db = context["db"]
res = db.query(ORDER_TABLE, filters=[eq("status", "open")],
               sort=[{"field": "created_at", "order": "desc"}], limit=50)
if not res.get("success"):
    # code= needs SDK 8.8.0 or later; leave it out on older versions
    return error_response(500, "The orders could not be read. Try again later.",
                          code="QUERY_FAILED", event=event)
rows = res["data"]["records"]        # res["data"]["total"] is the full count

res = db.update(ORDER_TABLE, filters=[eq("id", order_id)], updates={"status": "shipped"})
if not res.get("success"):
    ...
```

Details, with all write rules and examples:
[references/data.md](references/data.md).

## Capabilities and roles, in short

- Base roles: `viewer` < `member` < `admin` < `owner`. Each holds the capabilities of the role
  before it.
  - `viewer`: `scope.read`
  - `member`: adds `data.write`
  - `admin`: adds `members.*`, `settings.write`, `audit.read`, `data.export`, `data.import`,
    `roles.define`
  - `owner`: adds `owners.manage`, `scope.delete`
- An app names its own capabilities `app.<name>` and declares them in a `Registry`. A table that
  an app capability claims needs that capability. `data.write` is not sufficient.
- Some capabilities need a recent sign-in (step-up). An old sign-in gets 403 `reauth`.

Details: [references/routes-and-auth.md](references/routes-and-auth.md).

## Other topics

| Topic | Reference |
|---|---|
| Secrets and config, files (upload and download URLs), mail and notification channels | [references/secrets-files-mail.md](references/secrets-files-mail.md) |
| Scheduled jobs, the seed, service users, `ajna.manifest.json` | [references/jobs-and-seed.md](references/jobs-and-seed.md) |
| Errors and refusal codes | [references/errors.md](references/errors.md) |
| Add, rename, convert or retire a field | [references/field-migrations.md](references/field-migrations.md) |

## What this skill does not cover

- Running the app on your computer, test data, `ibex set` for your own values, and sending a
  pull request with the CLI: run `ibex --help` and `ibex more`. A later ibex release adds
  `ibex skills`, which installs the ibex skill.
- The UI: see the `ajna-app-ui` skill.
- Tests: see the `ajna-app-testing` skill.
- Pull request rules: see the `ajna-pull-requests` skill.
