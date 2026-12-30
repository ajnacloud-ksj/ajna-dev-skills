# SDK API: the CRUD factory, plugin hooks and events

Part of the [SDK API reference](sdk-api.md): `make_crud_handlers`, its routes and exact
behaviour, `Lifecycle` hooks, `PluginReject` and events.
Checked against SDK 8.12.1. "8.3.0" means: in SDK 8.3.0 and later. Do not read, search or
copy the installed SDK source. Read only the section that your task needs (grep its heading).

## Contents

- [7. The CRUD factory](#7-the-crud-factory)
- [8. Plugin hooks and events](#8-plugin-hooks-and-events)

---

## 7. The CRUD factory

### `make_crud_handlers(table_prefix='app_', schemas=None, lifecycle=None, pagination=None, list_config=None, ...)` (8.3.0)

`from ajna_cloud import make_crud_handlers`. `schemas` is `{logical_name: schema_dict}`. A
schema dict has `fields` (each: `required`, `type` of `string`/`number`/`integer`/`boolean`/
`email`, `min`, `max`, `pattern`, `enum`) and `write_capability` (default `data.write`).
`lifecycle` is `{logical_name: {Lifecycle.BEFORE_CREATE: fn, ...}}` ([section 8](#8-plugin-hooks-and-events)).

| Method | Route | Answer |
|---|---|---|
| `crud.list(name)` | `GET` list | 200 `{success, data, count, total, limit, offset, pagination}`. Query: `?limit=&offset=`, `?field=value`, `?field__op=value`, `?sort=field:desc`, `?filters=<JSON groups>`. A failed read: 403 for an access denial, else 500 with a fixed sentence (never an empty list) |
| `crud.get(name, id_param='id')` | `GET` one | 200 the row (with `version`), 404 |
| `crud.create(name)` | `POST` | 201 the row; 400 on validation |
| `crud.update(name, id_param='id')` | `PUT` | 200 the row; 404; 409 on a stale version |
| `crud.delete(name, id_param='id')` | `DELETE` | Soft delete. 204, 404 |
| `crud.undelete(name, id_param='id')` | `POST .../{id}/undelete` (the `Router.crud` path) | 200 `{id, restored: true}` |
| `crud.count(name)` | `GET .../count` | 200 `{success, data: {count}}` (rows not deleted) |
| `crud.duplicate(name, id_param='id')` | `POST .../{id}/duplicate` | 201 a new copy (body fields override) |
| `crud.bulk(name)` | `POST .../bulk` | Update or delete by filter: `{filter, op: "update"|"delete", changes?, dry_run (default true), max_affected?}` → `{affected, dry_run, op}` |
| `crud.distinct_values(name, field_param='field')` | `GET .../{field}/distinct` | The distinct values of a field |
| `crud.list_views(name)`, `crud.save_view(name)`, `crud.delete_view(name)` | saved views | The person's own saved list views |
| `crud.pagination_config(name)`, `crud.list_config(name)` | config | The page-size and column settings for the UI |

Exact behaviour (8.12.1):

- **Create:** checks `required` (present and not empty) and the rules of each present field.
  It keeps `id`, `created_at`, `updated_at`, `created_by` and `updated_by` from the body when the
  caller sends them; else it sets `id` (a new UUID), `created_at` and `updated_at` (UTC ISO 8601
  with `+00:00`; a `timestamp` column gets naive UTC), `created_by`/`updated_by` (the person's
  email, else user id). From 8.12.0 a body that names a system column (`_version`,
  `_deleted` and the other names that start with `_`) gets 400 `SYSTEM_COLUMN`.
- **Update:** partial. It checks only the rules of the fields that are present (`required` is
  not checked). It drops `id` and `created_at`, and sets `updated_at` and `updated_by`. A failed
  write answers 404.
- **Optimistic concurrency:** send the row's `version` as an `If-Match: <version>` header (or a
  `version` field in the body; the header wins). The update then matches only that version: a
  stale version answers 409 with the current row; a missing row 404. Without it, there is no
  check.
- **A failed write** on create can answer 500 with the data service's own text. Wrap create and
  update with an allow-list of fields and a fixed sentence (see
  [data.md](data.md#the-crud-factory)).

---

## 8. Plugin hooks and events

`from ajna_cloud import Lifecycle, run_hook, PluginReject, register_event, emit_event` (8.3.0)

- `Lifecycle`: `BEFORE_CREATE`, `AFTER_CREATE`, `BEFORE_UPDATE`, `AFTER_UPDATE`,
  `BEFORE_DELETE`, `AFTER_DELETE`. Use them in `make_crud_handlers(lifecycle=...)`. A hook is
  `fn(ctx)`; `ctx` has `record`, `entity`, `event`, `db`, `tenant` and `auth`. A before hook can
  return a new dict: it is the row to write. An after hook that fails is logged; the write
  stays.
- `run_hook(hook, ctx, default)`: runs the organisation's plugin for `hook`, else
  `default(ctx)`.
- `PluginReject` (a `CallerError`): raise it in a hook to refuse the operation; the CRUD answers
  400 with its body.
- `register_event(name, *, label=None, entity=None) -> str`: declare an event at import.
- `emit_event(db, name, record=None, *, sync=False)`: run the plugins bound to the event (for
  example a notification). It runs in the background by default.

```python
register_event("order.shipped", entity="orders")

def _stamp(ctx):
    record = ctx["record"]
    return {**record, "status": record.get("status") or "new"}

_crud = make_crud_handlers(table_prefix=TABLE_PREFIX, schemas={ORDERS: _ORDER_SCHEMA},
                           lifecycle={ORDERS: {Lifecycle.BEFORE_CREATE: _stamp}})
```
