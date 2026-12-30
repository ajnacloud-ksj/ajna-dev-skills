# SDK API: app, routing and SDK route maps

Part of the [SDK API reference](sdk-api.md): the Router, `create_lambda_app`, the SDK route maps
and handler factories (people, audit, export, import, field config), request helpers and logs.
Checked against SDK 8.12.1. "8.3.0" means: in SDK 8.3.0 and later. Do not read, search or
copy the installed SDK source. Read only the section that your task needs (grep its heading).

## Contents

- [1. App and routing](#1-app-and-routing)
- [16. SDK route maps and handler factories](#16-sdk-route-maps-and-handler-factories)
- [17. Request helpers](#17-request-helpers)
- [18. Logs](#18-logs)
- [21. Not for app code](#21-not-for-app-code)

---

## 1. App and routing

### `Router(routes=None, *, public_routes=None, capability_policy=None)` (8.3.0)

`from ajna_cloud import Router`

| Parameter | Type | Meaning |
|---|---|---|
| `routes` | `{(METHOD, path_template): handler}` | The routes. `{name}` in a path is a path parameter |
| `public_routes` | `set` of `(METHOD, path_template)` | Extra routes with no sign-in |
| `capability_policy` | `{(METHOD, path_template): "capability"}` | A gate above `scope.read` for one route |

| Method | Meaning |
|---|---|
| `router.add(method, template, handler)` | Add one route |
| `router.get(template)`, `.post`, `.put`, `.delete`, `.patch` | Decorators that add a route |
| `router.include(routes)` | Merge another route table |
| `router.crud(path, table, handlers, *, id_param='id', methods=('list', 'create', 'get', 'update', 'delete', 'count', 'undelete'))` | Add the standard CRUD routes of a table in one call (`handlers` is a `make_crud_handlers` object) |

Every route that is not public is gated: a signed-in member with `scope.read` (or the
`capability_policy` value). Public: the SDK's own public routes, every path that starts with
`/v1/public/`, and `public_routes`. Path parameters arrive in `event["pathParameters"]`.

```python
router = Router({('GET', '/v1/orders'): orders.list_orders})
router.add('POST', '/v1/orders/export', orders.export_orders)
```

### `create_lambda_app(router, settings, *, schema_dir=None, service_name=None, async_workers=None, db_factory=None, db_admin=None, ...)` (8.3.0)

`from ajna_cloud import create_lambda_app`

Returns the entry point `lambda_handler(event, context)`. Give it the values of the template's
`src/app.py`. `async_workers` is a `{name: worker}` map (sections [9](sdk-jobs.md#9-async-jobs) and
[13](sdk-jobs.md#13-scheduled-jobs-seed-schedules-and-actions)).

Each handler gets `context` with `db`, `schemas`, `settings`; `auth` (the verified person:
`user_id`, `email`) when there is a session; `scheduled_job` when the scheduler started the
request.

### `make_tenant_db_factory(settings)` (8.3.0)

`from ajna_cloud.app import make_tenant_db_factory`. Builds `context["db"]` for each request: the
organisation of `X-Tenant-ID` and the signed-in person. With no header, the first data call is
400 `TENANT_REQUIRED`.

---

## 16. SDK route maps and handler factories

| Function | Version | Gives |
|---|---|---|
| `make_auth_handlers(app_prefix).auth_routes()` | 8.3.0 | `/v1/auth/me`, logout, config and the cookie-session routes |
| `make_me_routes(*, app_name, authenticator_name=None)` | 8.3.0 | `/v1/me` routes: profile, password, sign out everywhere, memberships. The two authenticator routes are there only with `authenticator_name` (the template does not pass it) |
| `make_people_routes()` | 8.3.0 | `GET /v1/people` (`scope.read`): `{people: [{sub, display_name, email?}]}` |
| `make_health_handlers(service_name=None)` | 8.3.0 | `.check`, `.ready`, `.status` |
| `make_tenant_config_handlers(...)` | 8.3.0 | `.get_config` for `GET /v1/public/tenant/{slug}/config`. Keep the template's call |
| `make_tenant_admin_handlers(table='app_tenant_config')` | 8.3.0 | `.get_tenant`, `.update_tenant` for `GET/PUT /v1/admin/tenants/{tenant_id}` (the request's own organisation record) |
| `make_audit_handlers()` | 8.3.0 | `.list_changelog` (`GET /v1/audit/changelog`), `.get_record_history` (`GET /v1/audit/record-history`), `.get_record_changelog`. Need `audit.read` |
| `make_export_handlers(default_limit=10000, expiration_secs=3600, schemas=None, table_prefix='app_', ...)` | 8.3.0 | `.export_table` for `POST /v1/{table}/export` (`data.export`): a CSV and its download address |
| `make_import_handlers(table_prefix='', default_table='', id_field='id', max_records=1000, ...)` | 8.3.0 | `.import_records` for `POST /v1/{table}/import` (`data.import`), CSV, Excel or JSON |
| `make_field_config_handlers(table='app_tenant_field_config', schemas=None)` | 8.3.0 | Custom fields of each organisation: `.list_field_config`, `.list_effective_schema`, `.upsert_field_config`, `.delete_field_config`, `.reorder_field_config`. Reads need `scope.read`, changes `settings.write` |

All are in `from ajna_cloud import ...` except `make_people_routes`
(`ajna_cloud.handlers.people`) and `make_storage_handlers` (`ajna_cloud.handlers.storage`).
Spread the route maps into the Router. Never hand-list their routes. The template's
`src/handlers/imports.py` and `exports.py` show the import and export wiring.

`custom_field_has_key(key)` (from `ajna_cloud`) emits `has_key`, which the data service
refuses: do not use it. `custom_field_filter(key, value)` emits an `eq` filter on the field
`custom_fields['<key>']`; ask the maintainers before you rely on it.

---

## 17. Request helpers

| Function | Version | Meaning |
|---|---|---|
| `ajna_cloud.http.parse_body(event) -> dict` | 8.3.0 | The JSON body as a dict |
| `ajna_cloud.http.get_query_params(event) -> dict` | 8.3.0 | The query string parameters (`{}` when none) |
| `ajna_cloud.http.int_param(value, default, *, minimum=None, maximum=None) -> int` | 8.3.0 | A number from the request, with a default and limits |
| `ajna_cloud.get_user_id(event)` | 8.3.0 | The verified person's user id, or `None` |
| `ajna_cloud.get_user_email(event)` | 8.3.0 | The person's email, or `None` |
| `ajna_cloud.get_user_display_name(event)` | 8.3.0 | A readable name for the person |

```python
from ajna_cloud.http import get_query_params, int_param

limit = int_param(get_query_params(event).get("limit"), 50, minimum=1, maximum=500)
```

---

## 18. Logs

`from ajna_cloud.logger import logger, log_handler` (8.3.0). `@log_handler` writes two
structured lines for each request, with one `request_id`: the request line and the
`request_completed` line. `logger.info/warning/error(...)` writes one line.

---

## 21. Not for app code

The platform wires these into `create_lambda_app` and sets their configuration. App code does not
call them: origin verification (`verify_origin_or_403`), the IP allow-list
(`enforce_ip_allowlist`) and the rate limit middleware (`make_rate_limit_middleware`). If your
app needs a network or rate limit, ask the maintainers.
