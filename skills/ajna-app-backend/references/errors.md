# Errors and troubleshooting

Checked against SDK 8.12.1 and the app templates. The function signatures are in
[sdk-auth.md](sdk-auth.md#4-responses-and-errors).

## Answer an error

```python
from ajna_cloud.http import respond, error_response

return respond(400, {"error": "'name' is required"}, event=event)

try:
    ...
except Exception as exc:
    # SDK 8.8.0 and later:
    return error_response(500, "The order could not be saved. Try again later.", exc,
                          event=event, code="ORDER_SAVE_FAILED")

# SDK below 8.8.0 (only if your app is older than the template): do not pass exc
except Exception as exc:
    logger.error("order save failed: %s", type(exc).__name__)
    return error_response(500, "The order could not be saved. Try again later.", event=event)
```

- `error_response(status, message, exc=None, event=None, *, code=None)` sends
  `{"error": message}`, plus `"code"` only when you give `code`. It writes the exception to the
  server log.
- **From 8.8.0** the body never holds the exception text. `code=` is in 8.8.0 and later.
- **Before 8.8.0** the body also gets `"detail": str(exc)` when `ENVIRONMENT` is
  `development`, `dev`, `local` or `test`, or `DEBUG_RESPONSES` is true. So below 8.8.0, do not
  pass `exc`: log it yourself, as above.
- Never return `str(exc)` to the caller. The text of an exception can hold internal names, SQL
  or the data service's own text.
- Always pass `event`, so that the response has the correct CORS headers.

## An error that the caller can correct (SDK 8.8.0 and later)

Raise a subclass of `CallerError` for a request that the caller can correct, with text that you
wrote:

```python
from ajna_cloud.errors import CallerError

class QuantityInvalid(CallerError):
    status = 400
    code = "QUANTITY_INVALID"
    default_message = "The quantity must be a whole number above zero."
```

Only a `CallerError` text can reach a response (through `body()`). Raise it only with your own
text, never with the text of another exception.

## Refusals that the SDK answers for you

These refusals derive from `BaseException`. An `except Exception` in a handler does not catch
them, so a 403 does not become a 500. The Router and `create_lambda_app` answer them.

| Status | Code | Meaning | What the UI does |
|---|---|---|---|
| 401 | `person_session_required`, `sign_in_required` | No signed-in person | Sign in again |
| 403 | `forbidden` (+ `capability`) | The person does not hold the capability | "You don't have access to …" (the UI's sentence) |
| 403 | `reauth` | The sign-in is too old for a step-up capability | Ask to sign in again |
| 403 | `NOT_A_MEMBER` | The person has no role in this organisation | Say "ask an admin to invite you" |
| 403 | `MEMBERSHIP_SUSPENDED` | The person's access is suspended | Say "ask an admin to restore it" |
| 503 | `capabilities_unavailable` | The access check could not run now | "Try again" |
| 400 | `TENANT_REQUIRED`, `TENANT_INVALID`, `TENANT_MISMATCH` | The organisation header is missing or bad | Choose an organisation |
| 403 | `TENANT_HOST_MISMATCH` (SDK 8.3.1) | The page is on the door (address) of another organisation than `X-Tenant-ID` names | Open the app on the organisation's own address |
| 503 | `DOORS_UNAVAILABLE` (SDK 8.3.1) | The organisation of the address could not be checked | "Try again" |

A refusal body is `{"code": ..., "error": ...}`. The `error` text is written for the person.

Two names for one case: the data service says `AUTH_NOT_MEMBER` (you can see it in a log). The
app answers the person with 403 `NOT_A_MEMBER`. Both mean that the person has no role in this
organisation. Some messages say "workspace" for organisation ("Choose a workspace to
continue."): it is the same thing.

## Data answers

A data call returns `{"success": False, "error": ...}` on a failure. It does not raise. Check
`success` and answer with `error_response`. A read failure is not an empty list: never show
"no data" for a failed read.

A table that db-setup did not create yet can read as empty in `paginate` and the CRUD list
handlers. In your own code, use `is_table_not_found(result)` (from `ajna_cloud`) to tell this
case from other failures.

## Logs

```python
from ajna_cloud.logger import logger, log_handler

@log_handler           # two lines for each request (request, request_completed), one request_id
def handler(event, context):
    logger.info("order shipped: %s", order_id)
```

- Log ids and counts. Never log a secret, a token, a password or a whole request body.
- Log an exception type and your own sentence. The text of an exception can hold an address or
  a value.

## Troubleshooting on your computer

| Symptom | Do this |
|---|---|
| The app does not start, or something is wrong with the computer | `ibex doctor`. It checks the computer and the app, and says what to do |
| A request fails and you want the detail | `ibex logs -f` shows the backend log (the log line of each request has a `request_id`) |
| Your test data is in a bad state | `ibex reset` empties it. The next start makes the tables and the seed rows again |
| Docker is not running, the GitHub sign-in or the Ajna sign-in expired | `ibex doctor` names the step. `ibex login` signs in again |

Messages that you can see when you run the app as a developer:

| Code | Meaning | Do this |
|---|---|---|
| `DEV_AREA_NOT_A_DEVELOPER` | You are not a developer of this app in this organisation | Ask an owner or admin of the organisation to add you on the Portal's Developers page |
| `APP_NAME_NOT_SET` | `.ajna/app-name` still holds the template's placeholder | Write the app's registry id there (ask the maintainers for it) |
| `DEV_DOOR_ZONE_REFUSED` | The zone of the address is not in `.ajna/dev-door-zones` | Use a zone from that committed list |

## Who to ask

Developers do not read the cloud logs of the dev system or of production. When a problem is not
on your computer, or you cannot fix it:

1. Open an issue on the app repository.
2. Write what you did, the time, the method and path (for example `POST /v1/orders`), the status
   and the `code` of the answer, and the organisation.
3. When you saw it on your computer, add the `request_id` from `ibex logs`.
4. Never paste a token, a cookie, a password or a secret into the issue.
