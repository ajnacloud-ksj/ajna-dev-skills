# Scheduled jobs, the seed and service users

Checked against SDK 8.12.1 and the app templates. The function signatures are in
[sdk-jobs.md](sdk-jobs.md).

## Who acts when no person is signed in

The SDK sends no keys. Each data call acts for one actor:

- in a request: the signed-in person;
- in a scheduled job or the seed: a declared service user of the app.

The app declares each service user in `ajna.manifest.json`, with its level, its tables and its
operations. The data service enforces the manifest. A service user can touch only its declared
tables.

| Level | Use |
|---|---|
| `job` | Scheduled jobs and the seed |
| `event` | Webhook receivers (append-only on the webhook inbox) |
| `public` | Data that the app serves without a sign-in (also needs the manifest's `public` section) |

Give a service user a table only when its code reads or writes that table.

### The operations of a service user

- The `ops` of a service user apply to every table of that user. A user with
  `"tables": ["app_orders", "app_audit"], "ops": ["QUERY", "UPDATE"]` can update both tables.
- Valid `ops` for a `job` user: `QUERY`, `BATCH_QUERY`, `WRITE`, `UPSERT`, `UPDATE`, `DELETE`,
  `VECTOR_SEARCH`, `VECTOR_WRITE`, `NEXT_SEQUENCE`, `PEEK_SEQUENCE`, `EXPORT_CSV`,
  `GET_UPLOAD_URL`, `GET_DOWNLOAD_URL`. A job user must declare at least one.
- `HARD_DELETE` is not an op. List the tables in `hard_delete`. Each of them must also be in
  `tables`.
- A job user with no tables can hold only `GET_UPLOAD_URL` and `GET_DOWNLOAD_URL`.
- An `event` user has only `WRITE` (append), and no `hard_delete`.
- A `public` user declares no tables and no ops (it uses the manifest's `public` section).
- `platform_ops`: keep `[]`. Only the platform's own control app may declare platform ops.
- `public_files`: only for the `public` user.
- When a manifest breaks a rule: the app reads the manifest at start only when a `@scheduled`
  job with `service_user` loads it, and then the start stops with `ManifestError` (it names the
  rule). Else the bad manifest is found at the job registration after a deploy, with
  `MANIFEST_INVALID`.

Advice: one service user for each job, with the fewest ops and tables that the job needs. Do
not give one shared user every op. Two jobs that need different rights get two users.

## Add a scheduled job

1. Write the function. It takes `(event, context)` and returns a dict. `context["db"]` acts as
   the job for the run's organisation.
2. Decorate it with `@scheduled(<cron>, name=<job name>, service_user=<job user>)`. The cron
   has 5 fields, in UTC only: there is no time zone setting. Convert local times to UTC (for
   example 09:00 in UTC+5:30 is `30 3 * * *`).
3. Import its module in `src/app.py`. The import registers the job.
4. In `ajna.manifest.json`, add the tables that it uses to the job user, and declare the job in
   `jobs`.

```python
from datetime import datetime, timedelta, timezone
from ajna_cloud.app import scheduled
from ajna_cloud.logger import logger
from src.config.service_users import JOB_USER
from src.config.tables import WEBHOOK_INBOX_TABLE

INBOX_RETENTION_DAYS = 30


@scheduled("15 3 * * *", name="nightly-housekeeping", service_user=JOB_USER)
def housekeeping_worker(event, context):
    db = context["db"]
    cutoff = (datetime.now(timezone.utc) - timedelta(days=INBOX_RETENTION_DAYS)).isoformat()
    result = db.hard_delete(WEBHOOK_INBOX_TABLE,
                            filters=[{"field": "received_at", "operator": "lt", "value": cutoff}],
                            confirm=True)
    if not (isinstance(result, dict) and result.get("success") is True):
        # Raise: the scheduler reports the run as failed, and the next run tries again.
        raise RuntimeError(f"webhook inbox retention refused ({(result or {}).get('error')})")
    deleted = int(((result.get("data") or {}).get("deleted")) or 0)
    logger.info(f"housekeeping: pruned {deleted} row(s)")
    return {"deleted": deleted}
```

```json
"jobs": [
  {"kind": "scheduled", "name": "nightly-housekeeping", "schedule": "15 3 * * *",
   "service_user": "app-jobs"}
]
```

Rules:

- The name, the schedule and the service user in the manifest must be equal to the decorator.
- An undeclared job, or a declared job that is not in the code, stops the job registration with
  `JOBS_NOT_DECLARED`. The log names each job.
- The service user of a scheduled job must be a declared `job` user. A bad name stops the app
  start.
- A failed run must raise. A run that returns normally counts as a success.
- Write each job so that a second run does no harm (filters by time, stable ids).

## The seed: default rows for each organisation

db-setup creates the tables. Then the SDK runs the app's `seed_fn` as a one-shot job, as the
seed service user, for each organisation. It runs after each deploy and each new organisation.
The SDK records each run, so the seed runs once for each organisation and `seed_version`.

```python
_db_admin = make_database_admin_handlers(
    essential_tables=ESSENTIAL_TABLES,
    table_prefix=TABLE_PREFIX,
    confirm_token='DELETE_{{APP_NAME}}',
    schemas_dir=SCHEMA_DIR,
    seed_fn=seed_defaults,
    seed_service_user=SEED_USER,
    seed_version=1,               # raise it when the seed must run again
)
```

```json
"service_users": [
  {"name": "app-seed", "level": "job", "tables": ["app_tenant_config"],
   "ops": ["QUERY", "UPSERT"]}
],
"jobs": [{"kind": "seed", "service_user": "app-seed"}]
```

Rules for each seed step (from the template's `src/seed.py`):

- **Idempotent.** Read first. Write only what is missing, with a stable id and an upsert by id.
  A second run or a race must not double a row.
- **Fail loud.** A table that cannot be read is not an empty table. A refused write is a
  failure. Raise an exception: the seed job is then reported as failed and runs again.
- **Only declared tables.** The seed user must hold `QUERY` and also `WRITE` or `UPSERT`.
- The seed client acts for one organisation (`db.tenant_id`). There is no person.

```python
def seed_defaults(db, context):
    tenant_id = str(getattr(db, "tenant_id", "") or "").strip()
    if not tenant_id:
        raise SeedFailed("the seed job client has no tenant")
    existing = _records(db.query(
        TENANT_CONFIG_TABLE,
        filters=[{"field": "tenant_id", "operator": "eq", "value": tenant_id}],
        limit=1, use_cache=False))
    if existing is None:
        raise SeedFailed(f"{TENANT_CONFIG_TABLE} could not be read")
    if existing:
        return
    _upsert_by_id(db, TENANT_CONFIG_TABLE, [{"id": f"tenant-config-{tenant_id}", ...}])
```

## Schedules that people manage

An organisation's admins can run declared actions on a schedule (an Automations screen). The
SDK gives the routes and the worker:

```python
from ajna_cloud import make_schedule_handlers

sched = make_schedule_handlers(service_user="app-jobs")
routes = {
    ("GET",    "/v1/actions"):                 sched.list_actions,
    ("GET",    "/v1/schedules"):               sched.list_schedules,    # scope.read
    ("POST",   "/v1/schedules"):               sched.create_schedule,   # settings.write
    ("DELETE", "/v1/schedules/{name}"):        sched.delete_schedule,   # settings.write
    ("POST",   "/v1/schedules/{name}/run"):    sched.run_schedule,      # settings.write
    ("POST",   "/v1/schedules/{name}/pause"):  sched.pause_schedule,    # settings.write
    ("POST",   "/v1/schedules/{name}/resume"): sched.resume_schedule,   # settings.write
    ("GET",    "/v1/schedules/{name}/runs"):   sched.schedule_runs,     # scope.read
}
async_workers = {sched.WORKER_FN: sched.run_action_worker}   # give to create_lambda_app
```

- A schedule can name only an action that the app declares with
  `@action("<name>", tenant_schedulable=True)` (`ajna_cloud.actions`). It never names other
  code.
- The manifest must declare these runtime-made jobs, else their registration is refused. Use
  one `action` entry; `_ibex_schedule_run` is the SDK's worker name for them (`sched.WORKER_FN`):
  `{"kind": "action", "fn_name": "_ibex_schedule_run", "actions": [...], "service_user": ...}`.

## Webhooks

A webhook receiver checks the provider's signature first (an unsigned row must never reach the inbox), appends one row to the app's
`app_webhook_inbox` table, and answers 200 at once. A scheduled job processes the rows later.

```python
# src/handlers/hooks.py
from ajna_cloud import get_secret
from ajna_cloud.data_token import inbox_writer
from ajna_cloud.webhook_inbox import HmacSha256, receive_webhook
from src.config.settings import settings

CONNECTION_ID = "..."   # the webhook connection of the organisation: ask the maintainers


def partner_webhook(event, context):
    return receive_webhook(
        event,
        connection_id=CONNECTION_ID,
        provider="partner",
        verifier=HmacSha256(get_secret("PARTNER_WEBHOOK_SECRET"), "X-Partner-Signature",
                            encoding="base64"),
        write_row=inbox_writer(settings, connection_id=CONNECTION_ID),
        event_id_from="X-Partner-Delivery-Id",
    )
```

- Mount the route under `/v1/public/...`: a provider has no session.
- Verifiers: `HmacSha256`, `TimestampedHmac`, `JwtJwks`, `SharedSecretLegacy`. Use the one that
  the provider documents.
- The answer is 401 when the signature check fails, 400 or 413 for a body that cannot be kept
  (the limit is 256 KiB), and 500 when the write fails, so that the provider sends again.
- The row is written as the connection's `event` service user. The organisation comes from the
  connection, never from the request.
- The inbox is append-only. A repeated delivery is kept again. The processing job must remove
  doubles on both keys: `row_key(row)` (the provider's delivery id) and `body_key(row)` (the
  hash of the signed body). An event id header is often not signed.
- The processing job checks the content of each row again, before it acts.
- The template's nightly job removes old inbox rows (`hard_delete` with a time filter).

The webhook connection (its id and the organisation that it belongs to) is set up by the
platform. This skill cannot tell you how to get one: ask the maintainers.

## A one-time backfill

A backfill fills a field once in every organisation (for example in an expand and contract
change). Write it so that a second run changes nothing (it updates only the rows that still
need it). Two ways:

- **As a seed step** (it runs by itself): add the step to `seed_fn` and raise `seed_version`
  in `make_database_admin_handlers`. After the next deploy, the seed runs once for each
  organisation. Give the seed user the ops and tables of the step (for example `UPDATE` on
  `app_orders`).
- **As an action** (someone starts it): declare
  `@action("backfill_orders_quantity", tenant_schedulable=True)`, add it to the manifest
  `action` entry, and serve the schedule routes. An admin of each organisation (or a maintainer)
  creates a schedule for the action (`POST /v1/schedules`) and runs it now with
  `POST /v1/schedules/{name}/run`.

Ask the maintainers which way your app uses.
