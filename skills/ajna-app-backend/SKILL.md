---
name: ajna-app-backend
description: 'Use this whenever you change Python code in an Ajna app backend. Signs: ajna.manifest.json, src/schemas/*.json, `from ajna_cloud` imports. Use it to add an endpoint, a table, a field or a capability check. Use it for secrets, file uploads, mail, scheduled jobs and webhooks. Use it when a write does not persist, a page shows no data, or a request answers 400, 401, 403 or 503. It covers the SDK API, IbexDB reads and writes, errors and field changes.'
metadata:
  min_sdk: "8.3.0"
  checked_sdk: "8.12.1"
---

# Ajna app backend

An Ajna app backend is a Python 3.12 service. It uses the `ajna-cloud` SDK (import name
`ajna_cloud`). The SDK gives the router, the sign-in routes, the data client for IbexDB, the
capability checks, secrets, files, notifications and scheduled jobs. The app adds its own
tables, handlers and capabilities. This skill applies to SDK 8.3.0 and later (checked against
8.12.1). Each reference file names a later version where it applies.

Do not read, search or copy the SDK's installed source code. The SDK functions are in
[references/sdk-api.md](references/sdk-api.md) (an index of topic files). If neither answers
your question, stop and ask the maintainers. The app template is the reference shape. When this
skill and your app's code disagree, trust your app's code; if you cannot settle it, open an issue on the app repository.

**Step 0 of each task: read your SDK version** (`grep BASE_IMAGE docker-compose.local.yml`).
The `ajna-start-here` skill has the rules of each version. New words are in its
[glossary](../ajna-start-here/references/glossary.md).

## Where to look

Read only the row's section, not the whole file: `grep -n "<heading>" <file>`.

| Task | Read |
|---|---|
| New table with CRUD, or a new field | [recipes 1](references/recipes.md#1-new-table-with-crud-and-a-write-capability); [add a field](references/field-migrations.md#add-a-field-always-safe) |
| New permission, starter role, `capability_gen` | [recipes 2](references/recipes.md#2-new-permission-starter-role-and-the-capability-menu) |
| Check a capability; step-up (403 `reauth`) | [check](references/routes-and-auth.md#check-a-capability); [step-up](references/routes-and-auth.md#step-up-capabilities) |
| Routes, public routes, `src/app.py` | [routes-and-auth.md](references/routes-and-auth.md#the-shape-of-srcapppy) |
| Read: filters, sort, cache | [read](references/data.md#read); [operators](references/data.md#filter-operators) |
| Paging, search, count; totals (`aggregations`, `group_by`) | [pages](references/data.md#count-and-pages); [reads table](references/sdk-data.md#reads) |
| Write, update, upsert, delete | [write rules](references/data.md#write-rules); [delete](references/data.md#delete) |
| Concurrent update (stock) | [recipes 8](references/recipes.md#8-optimistic-update-with-update_if) |
| Scheduled job; service user ops | [recipes 3](references/recipes.md#3-nightly-job-with-one-filtered-update); [ops](references/jobs-and-seed.md#the-operations-of-a-service-user) |
| Async job (long export, import) | [sdk-jobs.md](references/sdk-jobs.md#9-async-jobs) |
| Seed rows; one-time backfill | [seed](references/jobs-and-seed.md#the-seed-default-rows-for-each-organisation); [backfill](references/jobs-and-seed.md#a-one-time-backfill) |
| Upload a file, save `file_key` | [recipes 4](references/recipes.md#4-file-upload-and-a-saved-file_key) |
| Import CSV or Excel | [recipes 5](references/recipes.md#5-import-with-row-checks-then-make_import_handlers) |
| Export CSV | [recipes 6](references/recipes.md#6-export-behind-dataexport) |
| Audit history, `record_audit_event` | [recipes 7](references/recipes.md#7-record-history-and-record_audit_event) |
| Secrets and config | [secrets](references/secrets-files-mail.md#secrets); [config](references/secrets-files-mail.md#config) |
| Email and notifications | [secrets-files-mail.md](references/secrets-files-mail.md#mail-and-notifications) |
| Webhooks | [jobs-and-seed.md](references/jobs-and-seed.md#webhooks) |
| Rename, convert, retire or remove a field | [the rule](references/field-migrations.md#the-rule) |
| Answer an error; 400, 401, 403, 503 codes | [answer](references/errors.md#answer-an-error); [refusals](references/errors.md#refusals-that-the-sdk-answers-for-you) |
| People of the organisation (store the `sub`) | [routes-and-auth.md](references/routes-and-auth.md#the-people-of-the-organisation) |
| Where a file goes (layout); add a Python package | [layout](references/app-structure.md#app-layout); [dependencies](references/app-structure.md#dependencies) |

The base image version: the `ajna-start-here` skill.

## Ground rules

1. **Never install `ajna-cloud` from public PyPI.** The package is private. A package with the
   same name on pypi.org is not the SDK. The app gets the SDK from its base image. Do not add
   `ajna-cloud` to `requirements.txt`.
2. **The app has no sign-in code.** People sign in at the platform. Spread the SDK route maps
   (`auth_routes()` and `make_me_routes`) into the router. Never write these routes by hand.
3. **Decide with capabilities, never with role names.** Use `@require("<capability>")` or
   `can(context, event, "<capability>")`. A role name is display text only. Write the
   capability as a literal string: the capability generator does not read constant names. A
   table that an app capability claims needs that capability: `data.write` is not sufficient.
   The base roles (`viewer` < `member` < `admin` < `owner`; `admin` adds `members.*` and more)
   are in [routes-and-auth.md](references/routes-and-auth.md#capabilities).
4. **Use `context["db"]` in a request.** It is the data client of the signed-in person in the
   request's organisation. Do not make your own client with a key. The SDK sends no keys.
5. **Check `success` on every data answer.** `db.query`, `db.write`, `db.update` and the other
   calls return `{"success": false, ...}` on a failure. They do not raise. An unchecked failure
   looks like an empty list.
6. **One write call for many rows.** Each write call makes one new table snapshot. Collect the
   rows and write them in one call. Never write one row per loop pass.
7. **`write` appends. It never merges.** To change fields of a row, use `db.update` with
   filters. To insert or merge by id, use `db.upsert` with an `id` filter.
8. **Never put an exception text in a response.** Use `error_response(status, "<your
   sentence>", ...)`. From SDK 8.8.0 it never sends the exception text. Below 8.8.0 it adds
   `"detail": str(exc)` in development settings when you pass `exc`: if your app is older than
   the template, do not pass `exc` and log the exception type yourself.
9. **Declare what runs without a person.** A scheduled job or the seed acts as a service user.
   Declare the service user, its tables and its jobs in `ajna.manifest.json`.
10. **Keep secrets out of code, rows, logs and responses.** Read them with `get_secret(name)`.
11. **The organisation comes only from the `X-Tenant-ID` header.** Never take an organisation
    id from the request body or a query parameter to read data. No header: the first data call
    answers 400 `TENANT_REQUIRED`. A person who is not a member gets 403 `NOT_A_MEMBER`.
12. **Every route that is not public needs a signed-in member with `scope.read`.** A path that
    starts with `/v1/public/` is public and has no session. Answer with
    `respond(status, body, event=event)`. Always pass `event`, for the CORS headers.

## App layout and the usual task

See [the layout](references/app-structure.md#app-layout). The usual task is
[add an entity](references/app-structure.md#add-an-entity-the-usual-task): table file, table
names, write capability, CRUD handlers, routes, the capability menu (never edit
`capabilities.generated.json` by hand), then tests.

## Reading and writing data, in short

```python
from ajna_cloud.filters import eq
from ajna_cloud.http import error_response
from src.config.tables import ORDER_TABLE

# inside a handler (event, context):

db = context["db"]
res = db.query(ORDER_TABLE, filters=[eq("status", "open")],
               sort=[{"field": "created_at", "order": "desc"}], limit=50)
if not res.get("success"):
    # add code="QUERY_FAILED" on SDK 8.8.0 or later
    return error_response(500, "The orders could not be read. Try again later.", event=event)
rows = res["data"]["records"]        # res["data"]["total"] is the full count

res = db.update(ORDER_TABLE, filters=[eq("id", order_id)], updates={"status": "shipped"})
if not res.get("success"):
    ...
```

## What this skill does not cover

- Running the app on your computer, test data, `ibex set` for your own values, and sending a
  pull request with the CLI: run `ibex --help` and `ibex more`. `ibex skills` (ibex 0.17.0
  and later) writes these skills into the app's folder.
- The UI: see the `ajna-app-ui` skill.
- Tests: see the `ajna-app-testing` skill.
- Pull request rules: see the `ajna-pull-requests` skill.
