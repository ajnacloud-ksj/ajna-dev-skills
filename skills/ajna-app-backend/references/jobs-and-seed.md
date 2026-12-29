# Scheduled jobs, the seed and service users

Source: `ajna_cloud.app.scheduled`, `ajna_cloud.scheduler.check_service_user`,
`ajna_cloud.manifest`, `ajna_cloud.handlers.admin`, and the template's
`src/handlers/housekeeping.py`, `src/seed.py`, `src/config/service_users.py` and
`ajna.manifest.json`.

## Who acts when no person is signed in

The SDK sends no keys. Each data call acts for one actor:

- in a request: the signed-in person;
- in a scheduled job or the seed: a declared SERVICE USER of the app.

The app declares each service user in `ajna.manifest.json`, with its level, its tables and its
operations. The data service enforces the manifest. A service user can touch only its declared
tables.

| Level | Use |
|---|---|
| `job` | Scheduled jobs and the seed |
| `event` | Webhook receivers (append-only on the webhook inbox) |
| `public` | Data that the app serves without a sign-in (also needs the manifest's `public` section) |

Give a service user a table only when its code reads or writes that table.

## Add a scheduled job

1. Write the function. It takes `(event, context)` and returns a dict. `context["db"]` acts as
   the job for the run's organisation.
2. Decorate it with `@scheduled(<cron>, name=<job name>, service_user=<job user>)`. The cron
   has 5 fields, in UTC.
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
- The names `ajna-db-setup-seed-...` and `_ajna_db_setup_seed` are reserved for the SDK.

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
- Declare these runtime-made jobs in the manifest `jobs` as one `action` entry:
  `{"kind": "action", "fn_name": "_ibex_schedule_run", "actions": [...], "service_user": ...}`.

## Webhooks

The SDK's `ajna_cloud.webhook_inbox` checks a provider's signature and appends one inbox row as
the `event` service user. A job then reads the inbox. This skill does not cover the details:
read the module and the template's `EVENT_USER`.
