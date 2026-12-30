# SDK API: async jobs, scheduled jobs, seed, manifest and webhooks

Part of the [SDK API reference](sdk-api.md): `submit_async_job`, `@scheduled`, the seed,
schedules and actions, `ajna.manifest.json`, `receive_webhook` and the verifiers.
Checked against SDK 8.12.1. "8.3.0" means: in SDK 8.3.0 and later. Do not read, search or
copy the installed SDK source. Read only the section that your task needs (grep its heading).

## Contents

- [9. Async jobs](#9-async-jobs)
- [13. Scheduled jobs, seed, schedules and actions](#13-scheduled-jobs-seed-schedules-and-actions)
- [14. The manifest](#14-the-manifest)
- [15. Webhooks](#15-webhooks)

---

## 9. Async jobs

For work longer than a request (an export, a large import).

| Function | Version | Meaning |
|---|---|---|
| `make_async_handlers(lambda_arn=None, table_prefix='app_', async_workers=None)` | 8.3.0 | `.submit_handler(fn_name, payload_extractor=None, capability=None)` gives a POST handler that starts a job; `.get_status` serves `GET /v1/jobs/{job_id}` |
| `submit_async_job(event, context, fn_name, payload, *, capability, job_id=None) -> dict` | 8.3.0 | Start an async job that the manifest declares (manifest `{"kind": "async"}`) that runs as the job user for the calling person. `{"job_id", "status"}` |
| `AsyncSubmitError(status, code, message)` | 8.3.0 | Raised by `submit_async_job`: `ASYNC_NOT_DECLARED` (400), `ASYNC_CAPABILITY_REQUIRED` (500), `ASYNC_CAPABILITY_REFUSED` (403), `ASYNC_NO_PERSON` (400), `ASYNC_TENANT_MISMATCH` (400), `ASYNC_JOB_ID_INVALID` (400) |

`from ajna_cloud import make_async_handlers, submit_async_job, AsyncSubmitError`. Give the
worker functions to `create_lambda_app(async_workers={fn_name: worker})`. Only the person who
started a job can read its result.

---

## 13. Scheduled jobs, seed, schedules and actions

### `@scheduled(cron, name=None, target="self", mode="worker", **opts)` (8.3.0)

`from ajna_cloud.app import scheduled`. `cron`: 5 fields, in UTC only (there is no time zone
setting). Pass `service_user="<declared job user>"`. The function is
`(event, context) -> dict`; `context["db"]` acts as the job for the run's organisation. Raise to
report a failed run. Declare the job in the manifest.

### `make_database_admin_handlers(essential_tables, table_prefix='app_', confirm_token='CONFIRM_DELETE', schemas_dir=None, seed_fn=None, seed_service_user=None, seed_version=1)` (8.3.0)

`seed_fn(db, context)` runs once for each organisation and each `seed_version`, as
`seed_service_user`, after a deploy and after a new organisation. Raise to report a failed seed.

### `make_schedule_handlers(service_user=None)` (8.3.0)

Handlers: `list_actions`, `list_schedules`, `schedule_runs` (`scope.read`); `create_schedule`,
`delete_schedule`, `run_schedule`, `pause_schedule`, `resume_schedule` (`settings.write`). Give
`{sched.WORKER_FN: sched.run_action_worker}` to `create_lambda_app(async_workers=...)`.

### `@action(name, *, label=None, description=None, params_schema=None, tenant_schedulable=False)` (8.3.0)

`from ajna_cloud import action`. Declares an action. Only an action with
`tenant_schedulable=True` can be scheduled by an organisation.

A one-time backfill (a seed step or an action): see
[jobs-and-seed.md](jobs-and-seed.md#a-one-time-backfill).

---

## 14. The manifest

`ajna.manifest.json`, at the repository root.

| Key | Meaning |
|---|---|
| `app` | The app's name |
| `version` | `1` |
| `service_users` | `[{name, level, tables, ops, hard_delete, public_files}]` |
| `public` | The public section (`{}` when the app serves no data without a sign-in) |
| `platform_ops` | Keep `[]`. Only the platform's own control app may declare platform ops |
| `jobs` | `scheduled` (`name`, `schedule`, `service_user`), `seed` (`service_user`), `async` (`fn_name`, `service_user`), `action` (`fn_name`, `actions`, `service_user`) |

- `level`: `job`, `event` or `public`. `public_files` is only for the `public` user.
- The rules of `ops`, and when the manifest is checked (`ManifestError`, `MANIFEST_INVALID`,
  `JOBS_NOT_DECLARED`), are in [jobs-and-seed.md](jobs-and-seed.md#the-operations-of-a-service-user).

---

## 15. Webhooks

`from ajna_cloud.webhook_inbox import receive_webhook, HmacSha256, TimestampedHmac, JwtJwks, SharedSecretLegacy, row_key, body_key`
and `from ajna_cloud.data_token import inbox_writer` (all 8.3.0).

### `receive_webhook(event, *, connection_id, provider, verifier, write_row, event_id_from=None, header_allow_list=("content-type", "user-agent"), max_body_bytes=262144) -> dict`

| Answer | When |
|---|---|
| 200 | The row was written |
| 401 `{"error": "unauthorized"}` | The signature check failed |
| 400 / 413 | The body is not UTF-8 text, or it is larger than `max_body_bytes` |
| 500 | A bad verifier setup, or the write failed (the provider sends again) |

### `inbox_writer(settings, *, connection_id, table="app_webhook_inbox")`

Returns `write_row`. It writes as the connection's `event` service user, for the organisation of
the connection.

### Verifiers

| Class | Signature | Use |
|---|---|---|
| `HmacSha256` | `(secret, header, encoding="hex", prefix=None)` | HMAC-SHA256 of the raw body in one header (`hex` or `base64`; `prefix` such as `"sha256="`) |
| `TimestampedHmac` | `(secret, header, tolerance_s=300)` | `t=<unix>,v1=<hex>` headers (signed payload `"<t>.<body>"`) |
| `JwtJwks` | `(jwks_url=None, header="Plaid-Verification", alg="ES256", max_age_s=300, body_hash_claim="request_body_sha256", ...)` | A signed JWT in a header, keys from a JWKS address |
| `SharedSecretLegacy` | `(secret, header=None, query_param=None)` | A static shared token in a header or a query parameter |

### The inbox row

`id`, `connection_id`, `provider`, `event_id` (from `event_id_from`, else the body hash),
`body_sha256`, `received_at`, `verify_mode`, `headers` (JSON text), `body`, `status` (`"new"`),
`attempts` (0), `error`, `processed_at`. `row_key(row)` is `(connection_id, event_id)`;
`body_key(row)` is `(connection_id, body_sha256)`. The processing job removes doubles on both.

A complete receiver, and the rules for the route and the processing job, are in
[jobs-and-seed.md](jobs-and-seed.md#webhooks).

The connection id comes from the platform: ask the maintainers.
