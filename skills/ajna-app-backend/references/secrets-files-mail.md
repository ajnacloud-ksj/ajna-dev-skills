# Secrets, config, files, mail and notifications

Source: `ajna_cloud.secrets`, `ajna_cloud.handlers.storage`, `ajna_cloud.notify`,
`ajna_cloud.handlers.notification_channels`, `ajna_cloud.mail_transport`, and the template's
`src/handlers/storage.py`.

## Secrets

```python
from ajna_cloud import get_secret

api_key = get_secret("PARTNER_API_KEY")            # None when it is not set
api_key = get_secret("PARTNER_API_KEY", "")        # with a default
```

- `get_secret(name, default=None)` reads the app's secret from the platform's secrets store. The
  value is cached in the warm container. When the store does not have the name, the process
  environment is used, then `default`.
- `get_secret(name, fresh=True)` reads the store now, past the cache. Use it only for a value
  that another container can change (for example an OAuth refresh token that the provider
  rotates). Each call is one store read: do not call it on each request.
- Never write a secret into a row, a log line, a response or the code.
- On your computer, give the app a secret with `ibex set NAME` (see the ibex skill).

### Secrets of one organisation

An organisation's own credential (for example its key for a partner service) has the name
`tenants/<tenant>/<NAME>`:

```python
from ajna_cloud import put_secret, get_secret, delete_secret, SecretsNotWritable

name = f"tenants/{tenant_id}/SHOPIFY_TOKEN"
try:
    put_secret(name, token)
except SecretsNotWritable:
    ...  # this deployment cannot store values: answer like an access refusal
value = get_secret(name)
delete_secret(name)            # an absent secret is not an error
```

- Only `tenants/<tenant>/...` names are written at run time. A flat name is the app's own tier,
  and the app does not write it.
- Some names are reserved for the platform. The store refuses them.
- Keep the secret NAME in a row (for example a `secret_ref` column), never the value.

## Config

```python
from ajna_cloud import get_config

timeout_s = int(get_config("PARTNER_TIMEOUT_S", "10"))
```

`get_config(name, default=None)` reads a value that is not a secret. The value is cached for the
life of the container. When the platform config has no such key, the process environment is
used, then `default`. Keep the default in one place (a constant or the settings class), not as
a literal in many handlers.

## Files

Files go through IbexDB's managed storage. The app makes no direct storage calls. The SDK gives
two routes:

```python
from ajna_cloud.handlers.storage import make_storage_handlers

_handlers = make_storage_handlers()

routes = {
    ('POST', '/v1/storage/upload-url'):   _handlers.get_upload_url,    # needs data.write
    ('POST', '/v1/storage/download-url'): _handlers.get_download_url,  # needs scope.read
}
```

### Upload

1. The UI sends `POST /v1/storage/upload-url` with
   `{"filename": "photo.jpg", "content_type": "image/jpeg", "folder": "avatars"}`.
   `expires_in` is optional (60 to 3600 seconds, default 300).
2. The answer is `{"upload_url", "file_key", "expires_in", "headers"}`.
3. The UI sends the file with `PUT upload_url`, with the `headers` of the answer. The `headers`
   can be empty.
4. The app keeps `file_key` in its row. It never keeps the URL: the URL expires.

### Download

1. The UI sends `POST /v1/storage/download-url` with `{"file_key": "..."}`. `expires_in` is
   optional (60 to 86400 seconds, default 3600). `variant` is optional for images: `thumb`,
   `medium` or `original`.
2. The answer is `{"download_url", "file_key", "expires_in"}`.

A `file_key` of another organisation (`tenants/<other>/...`) gets 403. Each key that the SDK
makes starts with the organisation's own prefix.

In app code, `db.get_upload_url(...)` and `db.get_download_url(...)` give the same URLs. For a
list of rows with file keys, `attach_signed_urls(...)` and `sign_many(...)` add signed URLs.

## Mail and notifications

The app does not call a mail service itself. Messages go out through notification channels.
The deployment chooses how email leaves (a mail service or an SMTP server). The same channel
works on every deployment.

### Channels that an organisation admin manages

```python
from ajna_cloud import make_notification_channel_handlers

channels = make_notification_channel_handlers()        # table app_notification_channels
routes = {**channels.notification_channel_routes(), ...}
```

| Route | Needs | Does |
|---|---|---|
| `GET /v1/notification-channels` | `settings.write` | Lists the organisation's channels. Never returns a URL |
| `POST /v1/notification-channels` | `settings.write` | `{name, type, url}` or `{name, type: "email", sender, recipient}` |
| `DELETE /v1/notification-channels/{id}` | `settings.write` | Removes the row and its secret |
| `GET /v1/notification-senders` | `settings.write` | The sender addresses that an email channel can use |

- The webhook URL of a channel is kept as a secret (`tenants/<tenant>/NOTIFY_<id>`). The row
  keeps only its name.
- Add the channel table to your schemas (the module's `SCHEMA` gives its fields).

### Send a message

`NotifyContext` sends one message, keeps an outbox row and records `sent` or `failed`. It never
raises.

```python
from ajna_cloud import NotifyContext, get_secret

notify = NotifyContext(db, secret_resolver=get_secret)

# to every channel of the organisation; the app passes data, the SDK renders it
results = notify.deliver(
    {"order": order_code, "status": "shipped"},
    to=channels.load_channels(db),
    subject="Order shipped",
    idempotency_prefix=f"order-shipped:{order_id}",
)
# results: [{"channel": name, "ok": bool, "detail": ...}, ...]

# one email
res = notify.email(sender="noreply@example.com", to="ops@example.com",
                   subject="Order shipped", html="<p>Order shipped</p>")
if not res.ok:
    ...
```

- A channel `type` is `email`, `smtp`, `slack`, `webhook` or `console` (log only, for local
  work). A type that the deployment does not enable fails visibly. It does not change to
  another channel.
- Use an idempotency key (or prefix) for a message that a retry can send again.
- `mail_senders()` lists the sender addresses that the deployment accepts. Do not ask the mail
  service yourself.
