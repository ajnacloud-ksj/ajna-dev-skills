# SDK API: secrets, config, files, mail, test helpers and the capability menu

Part of the [SDK API reference](sdk-api.md): `get_secret`, `put_secret`, `get_config`, the
storage routes, signed addresses, `NotifyContext`, `mail_senders`, `person_db` and
`capability_gen`.
Checked against SDK 8.12.1. "8.3.0" means: in SDK 8.3.0 and later. Do not read, search or
copy the installed SDK source. Read only the section that your task needs (grep its heading).

## Contents

- [10. Secrets and config](#10-secrets-and-config)
- [11. Files](#11-files)
- [12. Mail and notifications](#12-mail-and-notifications)
- [19. Test helpers and the capability menu](#19-test-helpers-and-the-capability-menu)

---

## 10. Secrets and config

`from ajna_cloud import get_secret, put_secret, delete_secret, SecretsNotWritable, get_config`

| Function | Version | Meaning |
|---|---|---|
| `get_secret(name, default=None, *, fresh=False)` | 8.3.0 | The secret; else the process environment, else `default`. `fresh=True` reads the store now, with no environment fallback |
| `put_secret(name, value) -> None` | 8.3.0 | On the cloud store, only `tenants/<tenant>/<NAME>` names. Raises `SecretsNotWritable` when the deployment cannot store values. Other deployments can have other rules |
| `delete_secret(name) -> None` | 8.3.0 | An absent secret is not an error |
| `get_config(name, default=None)` | 8.3.0 | A config value (not secret); else the process environment, else `default` |

```python
api_key = get_secret("PARTNER_API_KEY")
if not api_key:
    return error_response(503, "The partner service is not set up.", event=event)
```

On your computer: `ibex set PARTNER_API_KEY`.

---

## 11. Files

### `make_storage_handlers(upload_expires_range=(60, 3600), download_expires_range=(60, 86400), default_upload_expires=300, default_download_expires=3600)` (8.3.0)

`from ajna_cloud.handlers.storage import make_storage_handlers`

| Route | Needs | Request | Answer |
|---|---|---|---|
| `POST /v1/storage/upload-url` → `.get_upload_url` | `data.write` | `{filename, content_type, folder?, expires_in?}` | `{upload_url, file_key, expires_in, headers}` |
| `POST /v1/storage/download-url` → `.get_download_url` | `scope.read` | `{file_key, expires_in?, variant?}` (`thumb`, `medium`, `original`) | `{download_url, file_key, expires_in}` |

400 for a missing `filename`/`content_type`/`file_key` or an `expires_in` out of range; 403 for a
`file_key` of another organisation; 502 when the address could not be made. The route accepts
any content type: check type and size in the app. Before your own route saves a `file_key`
from the page, check its organisation: see [secrets-files-mail.md](secrets-files-mail.md#download).

### Signed addresses on list rows (8.3.0)

`from ajna_cloud import attach_signed_url, attach_signed_urls, attach_image_urls, sign_many`

| Function | Meaning |
|---|---|
| `attach_signed_url(db, records, *, key_field, url_field, fallback_key_field=None, variant=None, expires_in=3600)` | Adds one signed address to each row (in place), from the key in `key_field` |
| `attach_signed_urls(db, records, *, key_field, variants, field_template, expires_in=3600)` | One address for each variant, in fields named by `field_template` (for example `"{variant}_url"`) |
| `attach_image_urls(db, records, *, key_field='file_key', variants=..., field_template='{variant}_url', expires_in=3600)` | The image preset of `attach_signed_urls` |
| `sign_many(pairs, *, signer, expires_in=3600)` | Signs many `(file_key, variant)` pairs at once |

```python
rows = records_of(res)
attach_signed_url(db, rows, key_field="photo_key", url_field="photo_url", variant="thumb")
```

---

## 12. Mail and notifications

### `NotifyContext(db, *, secret_resolver=None, default_ttl_days=30)` (8.3.0)

`from ajna_cloud import NotifyContext`. Each send writes an outbox row and returns
`DeliveryResult(ok, detail)`. It never raises.

| Method | Meaning |
|---|---|
| `send(channel_type, *, rendered, config=None, secret_ref=None, recipient="", subject="", event_type="", idempotency_key=None)` | One send on one channel type |
| `email(*, sender, to, subject, html="", text="", **kw)` | One email |
| `slack(*, secret_ref=None, url=None, blocks=None, text="", **kw)` | One Slack message |
| `webhook(*, body, url=None, secret_ref=None, **kw)` | One HTTPS POST |
| `deliver(data, *, to, kind=None, template=None, subject="", event_type="", idempotency_prefix=None)` | Render `data` and send to each channel row of `to`; `[{channel, ok, detail}]` |

Channel types: `email`, `smtp`, `slack`, `webhook`, `console`.

```python
notify = NotifyContext(db, secret_resolver=get_secret)
res = notify.email(sender="noreply@example.com", to="ops@example.com",
                   subject="Order shipped", html="<p>Order shipped</p>")
```

### `make_notification_channel_handlers(*, table='app_notification_channels')` (8.3.0)

`.notification_channel_routes(prefix="/v1")`: `GET/POST /v1/notification-channels`,
`DELETE /v1/notification-channels/{id}`, `GET /v1/notification-senders` (all need
`settings.write`). `.load_channels(db)` returns the channel rows of the organisation.

### `mail_senders() -> dict` (8.3.0)

`{transport, senders, any_sender, note?}`: the sender addresses that the deployment accepts.

---

## 19. Test helpers and the capability menu

`from ajna_cloud.testing import person_db, role_name_hits`

| Function | Version | Meaning |
|---|---|---|
| `person_db(tenant, role_name, capabilities, base=None, *, auth_time=None, roles=None)` | 8.3.0 (`roles=` 8.5.0) | A fake request data client for a person. `base`: a fake that serves the data calls. `auth_time`: sign-in time in epoch seconds; `None` proves the `reauth` refusal |
| `role_name_hits(root, *, allowed=(), extra_names=()) -> list` | 8.5.0 | The places under `root` that decide on a role name; `[]` when clean |
| `ajna_cloud.auth.set_trusted_auth(event, {"user_id", "email"})` | 8.3.0 | Marks a test event as signed in |

### The capability menu generator (8.3.0)

```bash
python -m ajna_cloud.capability_gen src --table-prefix app_ --schemas src/schemas \
    --out capabilities.generated.json [--check]
```

It reads the code as text (it imports nothing). It fails on a check with no label, a label with
no check, a name that is not a literal, or (with `--check`) a stale file.

**When the SDK is not installed on your computer** (the usual case), run it in the app's base
image, which has the SDK:

```bash
IMAGE=$(awk '/BASE_IMAGE:/{print $2; exit}' docker-compose.local.yml)
docker run --rm -v "$PWD:/work" -w /work --entrypoint python "$IMAGE" \
    -m ajna_cloud.capability_gen src --table-prefix app_ --schemas src/schemas \
    --out capabilities.generated.json
```

The image comes from GitHub's package registry (the `read:packages` sign-in of
`ajna-start-here`). If you cannot run it, push: the CI check names what is wrong. Then ask the
maintainers.
