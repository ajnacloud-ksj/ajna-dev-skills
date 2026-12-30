# SDK API: the data client, filters and pages

Part of the [SDK API reference](sdk-api.md): `context["db"]` reads, writes, audit methods, files
and sequences; filter helpers, `paginate`, `filters_from_qs`; field changes.
Checked against SDK 8.12.1. "8.3.0" means: in SDK 8.3.0 and later. Do not read, search or
copy the installed SDK source. Read only the section that your task needs (grep its heading).

## Contents

- [5. The data client `context["db"]`](#5-the-data-client-contextdb)
- [6. Filters and pages](#6-filters-and-pages)
- [20. Field changes](#20-field-changes)

---

## 5. The data client `context["db"]`

All methods take the physical table name (`app_orders`), because the data service knows
only that name. Most methods also take `tenant_id=`
and `namespace=`; do not pass them in app code. Every method returns
`{"success": bool, "data": ..., "error": ...}` and does not raise on a data failure, unless the
table says otherwise. `db.tenant_id` is the organisation of the client.

### Reads

| Method | Version | Returns on success |
|---|---|---|
| `query(table, filters=None, sort=None, limit=50, offset=0, use_cache=True, include_deleted=False, projection=None, aggregations=None, group_by=None, skip_versioning=False)` | 8.3.0 | `data.records`; `data.total` only when `limit` is set and there are no aggregations |
| `batch_query(queries)` | 8.3.0 | Several reads in one round trip. `queries`: a list of `{"table", "filters"?, "limit"?, ...}`. `data.results` (same order), `data.errors` (`{index: message}`). Raises `ValueError` for an empty list |
| `get_by_id(table, record_id, use_cache=False)` | 8.3.0 | The row, or `None` (also `None` on a failed read) |
| `get_by_field(table, field, value, use_cache=False)` | 8.3.0 | The row, or `None` |
| `count(table, filters=None)` | 8.3.0 | An `int`; `-1` on a failure |
| `get_record_history(table, record_id, limit=50)` | 8.3.0 | `data.versions` (oldest first, at most 200), `data.count` |
| `query_changelog(table=None, record_id=None, since=None, until=None, user_id=None, operations=None, outcome=None, limit=100, offset=0)` | 8.3.0 | The audit log events of the organisation |
| `scope_people(id_token=None)` | 8.3.0 | `data.people`: `[{sub, display_name, email?}]`. Prefer the `/v1/people` route ([section 16](sdk-app.md#16-sdk-route-maps-and-handler-factories)) |

### Writes

| Method | Version | Meaning, and the answer on success |
|---|---|---|
| `write(table, records)` | 8.3.0 | Appends whole rows. `data.records`, `data.records_written` |
| `batch_write(table, records, batch_size=100)` | 8.3.0 | `write` in chunks; continues after a failed chunk. `{"success", "data": {"records"}, "total_written", "errors"}` |
| `update(table, filters, updates)` | 8.3.0 | One `updates` dict for all matched rows. `data.records_updated` (some versions: `rows_updated`). It does not change soft-deleted rows |
| `update_if(table, filters, updates) -> int` | 8.3.0 | The number of updated rows (0 when the precondition in `filters` failed) |
| `upsert(table, records, filters=None, updates=None)` | 8.3.0 | Rows that match `filters` get `updates`; the rest of `records` is inserted |
| `delete(table, filters)` | 8.3.0 | Soft delete (`_deleted=True`) |
| `undelete(table, filters)` | 8.3.0 | Restores soft-deleted rows. Raises `ValueError` with no filters |
| `hard_delete(table, filters, confirm=False)` | 8.3.0 | Removes rows for ever. `data.deleted`. Raises `ValueError` without `confirm=True` |
| `next_sequence(table, field, count=1, start=None, step=None, prefix=None, padding=None)` | 8.3.0 | `data.formatted` (for example `INV-000001`), `data.values` |
| `peek_sequence(table, field)` | 8.3.0 | The current and the next value, with no allocation |
| `add_columns(table, schema)` | 8.3.0 | Additive only; `schema` is `{"fields": {...}}`. `data.added_columns` |
| `record_audit_event(event_type, details)` | 8.3.0 | Adds an application event (for example `order.approved`) to the organisation's audit log |
| `export_csv(table, filters=None, projection=None, columns=None, sort=None, limit=None, filename=None, include_header=True, include_deleted=False, expiration_seconds=3600)` | 8.3.0 | A CSV file and a download address in `data` |

The manifest op of a service user for each call is its operation name: `query` → `QUERY`,
`update` and `undelete` → `UPDATE`, `write`/`batch_write` → `WRITE`, `upsert` → `UPSERT`,
`delete` → `DELETE`, `hard_delete` → the `hard_delete` table list.

### Files (data client)

| Method | Version | Meaning |
|---|---|---|
| `get_upload_url(filename, content_type, expires_in=300, tenant_id=None, folder=None)` | 8.3.0 | `data.upload_url` (or `url`), `data.file_key` (or `key`), `data.headers`. Prefer the storage route ([section 11](sdk-config.md#11-files)), which always answers `file_key` |
| `get_download_url(file_key, expires_in=3600, tenant_id=None, variant=None)` | 8.3.0 | `data.download_url` (or `url`) |
| `upload_file(file_data, filename, content_type, expires_in=300, folder=None)` | 8.3.0 | Upload bytes (or a base64 data URL) from the backend. `{"success", "key"}` |
| `delete_file(key) -> int` | 8.3.0 | 1 when deleted, 0 when there was no such file. Raises `FileDeleteError` when refused |

```python
from ajna_cloud.filters import eq

res = db.update("app_orders", filters=[eq("id", order_id)], updates={"status": "shipped"})
if not res.get("success"):
    return error_response(500, "The order could not be saved. Try again later.", event=event)
changed = (res.get("data") or {}).get("records_updated", 0)
```

`from ajna_cloud import is_table_not_found`: `is_table_not_found(result) -> bool` (8.3.0), true
when the answer says that the table does not exist yet.

---

## 6. Filters and pages

### Filter helpers (8.3.0)

`from ajna_cloud.filters import eq, ne, gt, gte, lt, lte, in_, like`. Each returns
`{"field", "operator", "value"}`. The operators, `is_null`, the empty `in` rule and the
`or`/`and` groups are in [data.md](data.md#filter-operators).

### `paginate(db, table, event, *, filters=None, sort=None, projection=None, default_limit=20, max_limit=500, use_cache=False) -> dict` (8.3.0)

`from ajna_cloud.query import paginate`. How it reads `limit`, `offset` and `page`: see
[data.md](data.md#count-and-pages).

### `filters_from_qs(qs, schema) -> list` (8.3.0)

`from ajna_cloud.query import filters_from_qs`. `schema` maps a query parameter to an operator,
or to `(operator, field)`. Only present, non-empty parameters make a filter. A `like` value gets
`%...%` when it has no `%`.

```python
qs = event.get("queryStringParameters") or {}
filters = filters_from_qs(qs, {"status": "eq", "search": ("like", "name")})
```

---

## 20. Field changes

`db.add_columns(table, schema)` (8.3.0) adds fields in code, as db-setup does. For every other
field change (rename, convert, retire, remove), follow the one rule in
[field-migrations.md](field-migrations.md).
