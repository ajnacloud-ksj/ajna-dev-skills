# Reading and writing data (IbexDB)

Source: `ajna_cloud.ibex` (`OptimizedIbexClient`), `ajna_cloud.filters`, `ajna_cloud.query`,
`ajna_cloud.handlers.crud`, and the template's `src/handlers/items.py` and `src/seed.py`.

In a request, `context["db"]` is the data
client. It acts for the signed-in person in the request's organisation. Data calls use the
physical table name (`app_orders`).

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
- Some refusals of the person (not a member, no capability) are raised by the SDK and answered
  as 401, 403 or 503. Your handler does not catch them. See [errors.md](errors.md).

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
`is_not_null`, `has_key`.

- `like` and `not_like` are case-sensitive. `ilike` and `contains` are not. `contains` adds the
  `%` signs itself.
- There is no `not_in`.
- To find an empty value, use `is_null`. Do not use `eq` with `None`.
- `has_key` tests a key of a `map` column (for example `custom_fields`).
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
  and `offset` (or `page`) from the query string and returns a complete response with
  `records`, `total`, `limit`, `offset`, `page` and `has_more`.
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

  Only the columns in `updates` change. Always give filters.
- To insert rows or keep them once by id (for example in a seed), use `upsert` with an `id`
  filter, as the template seed does:

  ```python
  ids = [r["id"] for r in rows]
  res = db.upsert("app_tenant_config", rows,
                  filters=[{"field": "id", "operator": "in", "value": ids}])
  if not (isinstance(res, dict) and res.get("success") is True):
      raise SeedFailed("upsert into app_tenant_config was refused")
  ```

- Use a STABLE id for a row that a re-run can write again (for example
  `f"tenant-config-{tenant_id}"`), not a new random id.

### 3. One `updates` dict for all matched rows

`update` and `upsert` give the SAME `updates` dict to every row that the filters match. To give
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
own handler only for work that the factory does not do.

## A complete handler

From the template's `query_items`, with the error answer of SDK 8.8.0 and later. The
template's current `query_items` returns `str(e)` to the caller: do not copy that.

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

On SDK 8.3.0 to 8.7.x, `error_response` has no `code` argument. Leave it out there.
