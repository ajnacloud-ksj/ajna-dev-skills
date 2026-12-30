# Recipes: the 8 most common backend tasks

Each recipe names the files to change and links the detailed section. Read only your recipe.
The recipes use only the SDK calls that the other reference pages describe. Checked against
SDK 8.12.1. The examples use an `orders` table (physical name `app_orders`).

1. [New table with CRUD and a write capability](#1-new-table-with-crud-and-a-write-capability)
2. [New permission, starter role and the capability menu](#2-new-permission-starter-role-and-the-capability-menu)
3. [Nightly job with one filtered update](#3-nightly-job-with-one-filtered-update)
4. [File upload and a saved `file_key`](#4-file-upload-and-a-saved-file_key)
5. [Import with row checks, then `make_import_handlers`](#5-import-with-row-checks-then-make_import_handlers)
6. [Export behind `data.export`](#6-export-behind-dataexport)
7. [Record history and `record_audit_event`](#7-record-history-and-record_audit_event)
8. [Optimistic update with `update_if`](#8-optimistic-update-with-update_if)

## 1. New table with CRUD and a write capability

Files: `src/schemas/orders.json`, `src/config/tables.py`, `src/capabilities.py`,
`src/handlers/orders.py`, `src/app.py`, `capabilities.generated.json`, `tests/test_orders.py`.

1. `src/schemas/orders.json`: `{"fields": {"id": {"type": "string", "required": true}, ...}}`.
   Every field has a `type`. db-setup creates the table.
2. `src/config/tables.py`: `ORDERS = 'orders'` and `ORDER_TABLE = physical(ORDERS)`.
3. `src/capabilities.py`: the physical name goes in `tables=`.

   ```python
   registry.capability("app.orders.write", "Change orders", tables=["app_orders"])
   ```
4. `src/handlers/orders.py`: the CRUD factory, with the write capability in the schema dict and
   the `safe_write` wrapper (an allow-list of fields and a fixed error sentence) of
   [data.md](data.md#the-crud-factory):

   ```python
   # the whole file, with its imports: app-structure.md, "Add an entity", step 4
   _ORDER_SCHEMA = {**json.load(_f), 'write_capability': 'app.orders.write'}
   _crud = make_crud_handlers(table_prefix=TABLE_PREFIX, schemas={ORDERS: _ORDER_SCHEMA})
   list_orders  = require("scope.read")(_crud.list(ORDERS))
   create_order = require("app.orders.write")(safe_write(_crud.create(ORDERS)))
   update_order = require("app.orders.write")(safe_write(_crud.update(ORDERS, id_param="order_id")))
   ```
5. `src/app.py`: add the routes to the existing `Router`. Keep every existing route.
6. Regenerate `capabilities.generated.json` ([recipe 2](#2-new-permission-starter-role-and-the-capability-menu), step 5).
7. Write the tests first (the `ajna-app-testing` skill).

Details: [app-structure.md](app-structure.md#add-an-entity-the-usual-task),
[sdk-crud.md](sdk-crud.md#7-the-crud-factory).

## 2. New permission, starter role and the capability menu

Files: `src/capabilities.py`, the handler, `tests/conftest.py`, `capabilities.generated.json`,
and in the UI `src/features/auth/capabilities.ts`.

1. Declare the capability and, if a role needs it, a starter role:

   ```python
   registry.capability("app.orders.approve", "Approve orders")
   registry.starter_role("order_approver", base="member", capabilities=["app.orders.approve"])
   ```

   Add `tables=` (physical names) when the generator cannot see the table in the code.
2. Check it with a literal string: `@require("app.orders.approve")` or
   `can(context, event, "app.orders.approve")`. Never compare role names.
3. Tests: add the name to `APP_CAPABILITIES` and to the starter roles in `ROLES`.
4. UI: add the name to `CAPABILITY` and a subject to `CAPABILITY_SUBJECT`.
5. Regenerate the menu in the base image (the SDK is not on your computer):

   ```bash
   IMAGE=$(awk '/BASE_IMAGE:/{print $2; exit}' docker-compose.local.yml)
   docker run --rm -v "$PWD:/work" -w /work --entrypoint python "$IMAGE" \
       -m ajna_cloud.capability_gen src --table-prefix app_ --schemas src/schemas \
       --out capabilities.generated.json
   ```

   Never edit the file by hand. CI runs the same command with `--check`.

Details: [routes-and-auth.md](routes-and-auth.md#declare-the-apps-capabilities),
[sdk-config.md](sdk-config.md#the-capability-menu-generator-830).

## 3. Nightly job with one filtered update

Files: `src/handlers/order_jobs.py` (new), `src/app.py` (import the module),
`src/config/service_users.py`, `ajna.manifest.json`, `tests/test_manifest.py`.

```python
from datetime import datetime, timedelta, timezone
from ajna_cloud.app import scheduled
from ajna_cloud.filters import eq, lt
from src.config.service_users import ORDER_JOB_USER      # "app-order-jobs"
from src.config.tables import ORDER_TABLE

@scheduled("30 3 * * *", name="nightly-expire-orders", service_user=ORDER_JOB_USER)  # UTC only
def expire_orders_worker(event, context):
    cutoff = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
    res = context["db"].update(ORDER_TABLE, filters=[eq("status", "open"), lt("created_at", cutoff)],
                               updates={"status": "expired"})       # one call, one updates dict
    if not (isinstance(res, dict) and res.get("success") is True):
        raise RuntimeError(f"order expiry refused ({(res or {}).get('error')})")  # a failed run raises
    data = res.get("data") or {}
    return {"updated": int(data.get("records_updated", data.get("rows_updated", 0)) or 0)}
```

```json
"service_users": [{"name": "app-order-jobs", "level": "job", "tables": ["app_orders"], "ops": ["QUERY", "UPDATE"]}],
"jobs": [{"kind": "scheduled", "name": "nightly-expire-orders", "schedule": "30 3 * * *", "service_user": "app-order-jobs"}]
```

The name, schedule and service user in the manifest must be equal to the decorator. A second
run must do no harm: the filter finds only rows that still need the change.

Details: [jobs-and-seed.md](jobs-and-seed.md#add-a-scheduled-job),
[sdk-jobs.md](sdk-jobs.md#13-scheduled-jobs-seed-schedules-and-actions).

## 4. File upload and a saved `file_key`

Files: `src/schemas/orders.json` (an optional `photo_key` string), `src/handlers/orders.py`,
`src/app.py`. The template already serves the storage routes (`make_storage_handlers`).

1. The page asks `POST /v1/storage/upload-url` (needs `data.write`), sends the file with
   `PUT upload_url` and the answer's `headers`, then sends `file_key` to your route. The page
   checks the type, the extension and the size before the upload.
2. Your route checks the organisation and the type again, and keeps the key, never the URL:

```python
from ajna_cloud import require
from ajna_cloud.filters import eq
from ajna_cloud.http import parse_body, respond, error_response
from ajna_cloud.request_tenant import request_tenant
from src.config.tables import ORDER_TABLE

PHOTO_TYPES = {"image/jpeg", "image/png"}

@require("app.orders.write")
def set_order_photo(event, context):           # PUT /v1/orders/{order_id}/photo
    body = parse_body(event)
    file_key = str(body.get("file_key") or "")
    if not file_key.startswith(f"tenants/{request_tenant(context)}/"):
        return respond(403, {"error": "This file does not belong to your organisation."}, event=event)
    if body.get("content_type") not in PHOTO_TYPES:
        return respond(400, {"error": "The photo must be a JPEG or PNG file."}, event=event)
    res = context["db"].update(ORDER_TABLE, filters=[eq("id", event["pathParameters"]["order_id"])],
                               updates={"photo_key": file_key})
    if not res.get("success"):
        return error_response(500, "The photo could not be saved. Try again later.", event=event)
    if not (res.get("data") or {}).get("records_updated", 0):
        return respond(404, {"error": "The order was not found."}, event=event)
    return respond(200, {"success": True}, event=event)
```

To show it: `POST /v1/storage/download-url` with `{file_key}`, or `attach_signed_url(db, rows,
key_field="photo_key", url_field="photo_url", variant="thumb")` on list rows.

Details: [secrets-files-mail.md](secrets-files-mail.md#files),
[sdk-config.md](sdk-config.md#11-files), and `files-upload` in the `ajna-app-ui` skill.

## 5. Import with row checks, then `make_import_handlers`

Files: `src/handlers/imports.py`, `src/app.py`, `requirements.txt` (`openpyxl`, only for
`.xlsx`). The SDK handler does not check the values in a row, so your route checks first.

```python
from ajna_cloud import make_import_handlers, require
from ajna_cloud.http import parse_body, respond

_import = make_import_handlers(default_table="app_plants", max_records=5000)
REQUIRED = ("name", "quantity")

def row_errors(rows):
    errors = []
    for number, row in enumerate(rows, start=1):
        missing = [f for f in REQUIRED if row.get(f) in (None, "")]
        if missing:
            errors.append({"row": number, "error": f"missing {', '.join(missing)}"})
    return errors

@require("data.import")                         # keep data.import: no app.* import capability
def import_plants(event, context):              # POST /v1/plants/import
    rows = parse_body(event).get("records")
    if not isinstance(rows, list) or not rows:
        return respond(400, {"error": "Send the rows in 'records'."}, event=event)
    errors = row_errors(rows)
    if errors:
        return respond(400, {"error": "Some rows are not valid.", "rows": errors}, event=event)
    return _import.import_records(event, context)  # one write call for the whole file
```

For a `csv` body or a `multipart/form-data` file, parse the rows first and check them in the
same way. Serve the checked route as the only import route of the table: do not also list the
table in `IMPORTABLE_TABLES`. Set `max_records` above the largest file. A body above about
6 MB goes through an upload and an async job.

Details: [data.md](data.md#import-a-csv-or-excel-file),
[sdk-app.md](sdk-app.md#16-sdk-route-maps-and-handler-factories).

## 6. Export behind `data.export`

Files: `src/handlers/exports.py` (the template wires `make_export_handlers` there), `src/app.py`.

- A whole table: the SDK route `POST /v1/{table}/export` (`.export_table`, needs `data.export`).
- A filtered export: your own route, with the same capability:

```python
# imports: require, eq, respond, error_response and ORDER_TABLE, as in recipe 4
@require("data.export")                       # never app.orders.export: admins decide who exports
def export_open_orders(event, context):        # POST /v1/orders/export
    res = context["db"].export_csv(ORDER_TABLE, filters=[eq("status", "open")],
                                   filename="open-orders.csv")
    if not res.get("success"):
        return error_response(500, "The export could not be made. Try again later.", event=event)
    return respond(200, {"success": True, "data": res["data"]}, event=event)  # CSV + download address
```

Add the route with `router.add('POST', '/v1/orders/export', exports.export_open_orders)`. When
a non-admin role needs the export, tell the developer so, and let the owner decide. For work
longer than a request, use an async job.

Details: [routes-and-auth.md](routes-and-auth.md#capabilities),
[sdk-data.md](sdk-data.md#writes), [sdk-jobs.md](sdk-jobs.md#9-async-jobs).

## 7. Record history and `record_audit_event`

Files: `src/app.py` (the template imports `src.handlers.audit`: keep its routes), the handler
that makes the change.

- The SDK audit handlers (`make_audit_handlers()`, need `audit.read`): `.list_changelog`
  (`GET /v1/audit/changelog`), `.get_record_history` (`GET /v1/audit/record-history`).
- Your own history route reads the versions of one row:

```python
# imports: require, respond, error_response and ORDER_TABLE, as in recipe 4
@require("audit.read")
def order_history(event, context):             # GET /v1/orders/{order_id}/history
    res = context["db"].get_record_history(ORDER_TABLE, event["pathParameters"]["order_id"], limit=50)
    if not res.get("success"):
        return error_response(500, "The history could not be read. Try again later.", event=event)
    return respond(200, {"success": True, "data": res["data"]["versions"]}, event=event)  # oldest first, at most 200
```

- An application event, after the change succeeded:

```python
res = db.record_audit_event("order.approved", {"order_id": order_id})
if not res.get("success"):
    return error_response(500, "The approval could not be recorded. Try again later.", event=event)
```

In the UI, show the history with `ActivityLog` (the `ajna-ui-library` skill).

Details: [sdk-data.md](sdk-data.md#reads), [sdk-data.md](sdk-data.md#writes),
[sdk-app.md](sdk-app.md#16-sdk-route-maps-and-handler-factories).

## 8. Optimistic update with `update_if`

Files: the handler. For plain CRUD, no code: send the row's `version` as `If-Match: <version>`
to the CRUD update; a stale version answers 409 with the current row.

```python
from ajna_cloud.filters import eq

MAX_TRIES = 3

def take_stock(db, stock_id, amount):
    for _ in range(MAX_TRIES):
        rows = records_of(db.query(STOCK_TABLE, filters=[eq("id", stock_id)], limit=1,
                                   use_cache=False))       # the read decides a write: no cache
        if rows is None:
            raise RuntimeError("stock read failed")
        if not rows or rows[0]["quantity"] < amount:
            return "refused"
        n = db.update_if(STOCK_TABLE,
                         filters=[eq("id", stock_id), eq("_version", rows[0]["_version"])],
                         updates={"quantity": rows[0]["quantity"] - amount})
        if n == 1:
            return "ok"
    return "conflict"                                     # answer 409 with a fixed sentence
```

`records_of` is in [data.md](data.md#the-answer-shape). `update_if` returns the number of
updated rows (0 when another writer changed the row). The SDK says that it is not a hard
guarantee.

Details: [data.md](data.md#6-concurrent-changes),
[sdk-crud.md](sdk-crud.md#7-the-crud-factory).
