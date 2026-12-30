# Reading and writing data (IbexDB)

Checked against SDK 8.12.1 and the app templates. The function signatures are in
[sdk-data.md](sdk-data.md) and [sdk-crud.md](sdk-crud.md).

In a request, `context["db"]` is the data
client. It acts for the signed-in person in the request's organisation. Data calls use the
physical table name (`app_orders`).

## Contents

- [The answer shape](#the-answer-shape)
- [Read](#read): [filter operators](#filter-operators), [the read cache](#the-read-cache),
  [count and pages](#count-and-pages)
- [Write rules](#write-rules): one call for many rows, CSV and Excel import, `write` against
  `update` and `upsert`, declared columns, timestamps, concurrent changes, failed writes
- [Delete](#delete)
- [Running numbers](#running-numbers)
- [The CRUD factory](#the-crud-factory)
- [A complete handler](#a-complete-handler)

## The answer shape

Every call returns a dict. It does not raise on a data failure.

```python
{"success": True,  "data": {"records": [...], "total": 120}}
{"success": False, "error": "..."}
```

- `total` is the full count of matching rows over all pages. It is there only when `limit` is
  set and there are no aggregations. The name is `total`, not `total_count`.
- Check `success` first. Code that reads `res.get("data", {}).get("records", [])` without the
  check turns a refusal or an outage into an empty list. The page then says "no data" when the
  read failed.
- Refusals of the person (not a member, no session, a check that cannot run, an old sign-in
  for a step-up capability) are raised by the SDK and answered as 401, 403 or 503. Your handler
  does not catch them. `can(...)` returns `False` for a capability that the person does not
  hold: only the person refusals raise. See [errors.md](errors.md).

```python
def records_of(res):
    """The rows of a read, or None when the read did not succeed."""
    if not (isinstance(res, dict) and res.get("success") is True):
        return None
    return list((res.get("data") or {}).get("records") or [])
```

## Read

```python
from ajna_cloud.filters import eq, in_, gte

res = db.query(
    "app_orders",
    filters=[eq("status", "open"), gte("total", 100)],   # AND-ed
    sort=[{"field": "created_at", "order": "desc"}],
    limit=50,
    offset=0,
)
```

`query` arguments:

| Argument | Default | Use |
|---|---|---|
| `filters` | none | A list of `{"field", "operator", "value"}`, joined with AND |
| `sort` | none | A list of `{"field", "order": "asc" or "desc"}` |
| `limit` | 50 | The most rows to return |
| `offset` | 0 | The first row to return |
| `use_cache` | `True` | Read from the in-memory cache of this container |
| `include_deleted` | `False` | Also return soft-deleted rows |
| `projection` | all columns | A list of column names |
| `aggregations`, `group_by` | none | For example `[{"function": "count", "field": "id", "alias": "n"}]` |
| `skip_versioning` | `False` | Faster read for an append-only table (events, logs) |

### Filter operators

`eq`, `ne`, `gt`, `gte`, `lt`, `lte`, `in`, `like`, `ilike`, `contains`, `not_like`, `is_null`,
`is_not_null`.

- `like` and `not_like` are case-sensitive. `ilike` and `contains` are not. `contains` adds the
  `%` signs itself.
- There is no `not_in`.
- To find an empty value, use `is_null` with the value `True`:
  `{"field": "shipped_at", "operator": "is_null", "value": True}`. `is_not_null` is the same.
  Any other operator with the value `None` is refused.
- Never send `in` with an empty list. When the list is empty, do not query.
- There is no `has_key`: the data service refuses it. Do not filter on map keys.
- Groups: a filter item can be `{"or": [...]}` or `{"and": [...]}`, nested. The top-level list
  is joined with AND:

  ```python
  filters = [eq("brand", "Acme"), {"or": [eq("status", "open"), eq("status", "hold")]}]
  ```
- `ajna_cloud.filters` gives helpers: `eq`, `ne`, `gt`, `gte`, `lt`, `lte`, `in_`, `like`.

### The read cache

`query` uses a short cache in each warm container by default. The cache key holds every
argument and the organisation. A write through the same client clears the cache of that table.

Pass `use_cache=False` when one of these is true:

- the read decides a write in this request (a duplicate check, an existence check);
- the read gives values that you write onto a record;
- you read again a record that this request wrote.

`get_by_id(table, id)` and `get_by_field(table, field, value)` read one row with no cache. They
return the row or `None`. `None` also comes back when the read failed. When the difference is
important, use `query` and check `success`.

### Count and pages

- `db.count(table, filters)` returns an integer. It returns `-1` when the count failed.
- `paginate(db, table, event, filters=..., sort=...)` (from `ajna_cloud.query`) reads `limit`
  and `offset` from the query string and returns a complete response with `records`, `total`,
  `limit`, `offset`, `page` and `has_more`. Send `offset`: `page` is read only when `offset` is
  absent or not a number.
- A handler that limits `limit` returns a partial page. Send `total` so that the UI can page.

## Write rules

### 1. One write call for many rows

Each `write`, `upsert`, `update` or `delete` call makes one new snapshot of the table. Many
single-row calls make many snapshots, and writes then become slow. The SDK logs a warning when
it sees three single-row writes to one table in three seconds.

```python
# WRONG: one snapshot for each row
for row in rows:
    db.write("app_readings", [row])

# CORRECT: one snapshot
res = db.write("app_readings", rows)
if not res.get("success"):
    raise RuntimeError(f"write failed: {res.get('error')}")
```

For a very large list, `db.batch_write(table, rows, batch_size=100)` writes in chunks. It
continues after a failed chunk and returns `success: False` with an `errors` list when any
chunk failed.

### Import a CSV or Excel file

Do not write your own file parser and row writer. `make_import_handlers` reads a CSV or `.xlsx`
file sent as `multipart/form-data` (a plain `<input type="file">`), or a JSON body with `records`
or `csv`. It needs the `data.import` capability. By default it writes the whole file in one
write call (one snapshot; many quick commits to one table can lose rows).

The template already wires it: `src/handlers/imports.py` makes one import route
(`POST /v1/<table>/import`) for each table in `IMPORTABLE_TABLES`, with `MAX_RECORDS = 5000`.
To import a new table, add it to `IMPORTABLE_TABLES`. In an app without that file:

```python
from ajna_cloud import make_import_handlers

_import = make_import_handlers(default_table="app_plants", max_records=5000)
routes = {("POST", "/v1/plants/import"): _import.import_records}
```

- `max_records` (default 1000) is the limit for one request. Set it above the largest file you
  expect; a bigger file is refused with an error, not cut.
- The handler does not check the values in a row (required fields, types, ranges). It reports
  only rows whose write failed, by their index. Check the rows yourself before the write: a
  small route of your own parses the file, refuses it with a 400 that names each bad row by its
  row number, and calls `_import.import_records(event, context)` only when every row is good.
- `.xlsx` needs `openpyxl` in `requirements.txt`. A CSV needs nothing.
- A request body is limited to about 6 MB. Thousands of short rows fit. For a bigger file, the
  UI uploads it first (`files-upload` in the `ajna-app-ui` skill gives the `file_key`), and an
  async job (`submit_async_job`, see [sdk-jobs.md section 9](sdk-jobs.md#9-async-jobs)) reads it with
  `db.get_download_url(file_key)` and writes it.

Do not keep a "latest value" table that you change on each event. Keep the events
(append-only) and calculate the latest value when you read.

### 2. `write` appends. It never merges

`db.write` inserts whole rows. It does not change an existing row with the same `id`. A second
write of the same rows doubles them.

- To change some fields of existing rows, use `update`:

  ```python
  res = db.update("app_orders", filters=[eq("id", order_id)],
                  updates={"status": "shipped", "updated_at": now})
  ```

  Only the columns in `updates` change. Always give filters. On success,
  `res["data"]["records_updated"]` is the number of changed rows (0 when no row matched;
  some data service versions name it `rows_updated`, as `update_if` also accepts).
- To insert rows or keep them once by id (for example in a seed), use `upsert` with an `id`
  filter, as the template seed does:

  ```python
  ids = [r["id"] for r in rows]
  res = db.upsert("app_tenant_config", rows,
                  filters=[{"field": "id", "operator": "in", "value": ids}])
  if not (isinstance(res, dict) and res.get("success") is True):
      raise SeedFailed("upsert into app_tenant_config was refused")
  ```

- Use a stable id for a row that a re-run can write again (for example
  `f"tenant-config-{tenant_id}"`), not a new random id.

### 3. One `updates` dict for all matched rows

`update` and `upsert` give the same `updates` dict to every row that the filters match. To give
rows different values, group the rows by their new value. Then send one `update` for each group
with `in_("id", ids)`. Do not send one `update` for each row.

### 4. Write only declared columns, with the declared types

- Write only fields that the table file declares. To add a field, add it to the table file
  first (see [field-migrations.md](field-migrations.md)).
- A `string` column holds text. To keep a dict in a `string` column, write `json.dumps(value)`
  and read it with `json.loads`. A `map` column (for example `custom_fields`) takes a dict.
- Give one column the same Python type in every row. Do not mix `1` and `"two"`.
- A partial row in `write` leaves the other columns empty. Use `update` to change fields.

### 5. Timestamps

A column of `type: timestamp` refuses a value with a zone offset ("expected no zone offset").

- Write naive UTC: `datetime.now(timezone.utc).replace(tzinfo=None).isoformat()`.
- `make_crud_handlers` converts `timestamp` columns to naive UTC for you.
- The template types `created_at` and `updated_at` as `string` and writes
  `datetime.now(timezone.utc).isoformat()`.
- When you send a timestamp to the UI, send it with an offset (or `Z`). A browser reads a time
  with no offset as local time.

### 6. Concurrent changes

Two writes to the same row can both pass. For a change that must see the current value (a
stock count), use `update_if` with the row's `_version`:

```python
n = db.update_if(
    "app_stock",
    filters=[{"field": "id", "operator": "eq", "value": sid},
             {"field": "_version", "operator": "eq", "value": ver}],
    updates={"quantity": new_qty},
)
if n != 1:
    ...  # another writer changed the row: read it again and retry, a fixed number of times
```

`update_if` returns the number of updated rows. The SDK says that it is not a hard guarantee.

### 7. A failed write can still be applied

A write that fails with a timeout or a 502, 503 or 504 can be applied in the data service.
Before you write again, read the rows back. Write code so that a second run of the same work
writes nothing new (stable ids, `upsert` by id).

## Delete

- `db.update(table, filters, ...)` does not change soft-deleted rows (only `undelete` reaches
  them).
- `db.delete(table, filters)` is a soft delete. The rows get `_deleted=True` and `query` does
  not return them. `query(..., include_deleted=True)` returns them.
- `db.undelete(table, filters)` restores them. It raises `ValueError` with no filters.
- `db.hard_delete(table, filters, confirm=True)` removes the rows for ever. It raises
  `ValueError` without `confirm=True`. A service user needs `hard_delete` for that table in the
  manifest.

## Running numbers

`db.next_sequence(table, field, count=1, prefix=..., padding=...)` gives the next number for
`table.field` in this organisation. The numbers have no gaps and are safe in parallel.
`data.formatted` holds the text (for example `INV-000001`), and `data.values` the numbers.

## The CRUD factory

`make_crud_handlers(table_prefix="app_", schemas={...})` gives handlers for list, get, create,
update, delete, undelete and distinct values. The schema dict can hold, for each field:
`required`, `type` (`string`, `number`, `integer`, `boolean`, `email`), `min`, `max`, `pattern`
and `enum`, and `write_capability` for the table. Prefer the factory for plain CRUD. Write your
own handler only for work that the factory does not do. The exact behaviour of each handler
(defaults, validation, answers, `If-Match` versions) is in
[sdk-crud.md](sdk-crud.md#7-the-crud-factory).

**Wrap the create and update handlers.** The factory takes the fields of the request body as
they are: on create, a caller can send its own `id`, `created_at`, `created_by` and other
columns, and the factory keeps them. (From SDK 8.12.0 it refuses the system columns that start
with `_` with 400 `SYSTEM_COLUMN`; `id` and `created_at` are still kept.) When a write fails, the factory's 500 answer can hold the data service's
own error text. Wrap each write handler with an allow-list of writable fields and a fixed error
sentence:

```python
# src/handlers/orders.py
import functools
import json

from ajna_cloud import make_crud_handlers, require
from ajna_cloud.http import respond
from src.config.tables import TABLE_PREFIX, ORDERS

#: The fields a person may send. id, created_at, created_by and the like are not here.
WRITABLE = frozenset({"code", "customer_sub", "status", "quantity", "price", "custom_fields"})


def safe_write(handler):
    @functools.wraps(handler)
    def wrapped(event, context):
        try:
            body = json.loads(event.get("body") or "{}")
        except json.JSONDecodeError:
            return respond(400, {"error": "Invalid JSON"}, event=event)
        if not isinstance(body, dict):
            return respond(400, {"error": "The request is not valid."}, event=event)
        clean = {k: v for k, v in body.items() if k in WRITABLE}
        resp = handler({**event, "body": json.dumps(clean)}, context)
        if resp.get("statusCode", 200) >= 500:
            return respond(resp["statusCode"], {"error": "The order could not be saved. Try again later.",
                                                "code": "ORDER_SAVE_FAILED"}, event=event)
        return resp
    return wrapped


_crud = make_crud_handlers(table_prefix=TABLE_PREFIX, schemas={ORDERS: _ORDER_SCHEMA})
create_order = require("app.orders.write")(safe_write(_crud.create(ORDERS)))
update_order = require("app.orders.write")(safe_write(_crud.update(ORDERS, id_param="order_id")))
```

`_ORDER_SCHEMA` is the schema dict of the `ajna-app-backend` skill's "Add an entity" step.
Test that a body with `id` or `created_at` does not change those columns, and that a failed
write answers the fixed sentence.

## A complete handler

From the template's `query_items` (SDK 8.8.0 and later). If your app is older than the
template and its SDK is below 8.8.0, leave out `exc` and `code`, and log the exception type
yourself (see [errors.md](errors.md#answer-an-error)).

```python
import json
from ajna_cloud import require
from ajna_cloud.http import respond, error_response
from ajna_cloud.logger import log_handler

@log_handler
@require('scope.read')
def query_items(event, context):
    db = context['db']
    try:
        body = json.loads(event.get('body') or '{}')
    except json.JSONDecodeError:
        return respond(400, {"error": "Invalid JSON"}, event=event)

    kwargs = {"limit": min(int(body.get('limit', 50)), 1000)}
    if body.get('filters'):
        kwargs['filters'] = body['filters']
    if body.get('sort'):
        kwargs['sort'] = body['sort']
    if int(body.get('offset', 0)) > 0:
        kwargs['offset'] = int(body['offset'])

    try:
        result = db.query(ITEM_TABLE, **kwargs)
    except Exception as exc:  # the store's failure: logged, a fixed answer
        return error_response(500, "The items could not be read. Try again later.", exc,
                              event=event, code="QUERY_FAILED")
    if not (result and result.get('success')):
        return error_response(500, "The items could not be read. Try again later.",
                              event=event, code="QUERY_FAILED")
    records = result.get('data', {}).get('records', [])
    return respond(200, {"success": True, "data": records, "count": len(records)}, event=event)
```
