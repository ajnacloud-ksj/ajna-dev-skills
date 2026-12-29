# Errors and refusals

Source: `ajna_cloud.http` (`respond`, `error_response`), `ajna_cloud.errors`,
`ajna_cloud.capabilities`, `ajna_cloud.request_tenant`.

## Answer an error

```python
from ajna_cloud.http import respond, error_response

return respond(400, {"error": "'name' is required"}, event=event)

try:
    ...
except Exception as exc:
    return error_response(500, "The order could not be saved. Try again later.", exc,
                          event=event, code="ORDER_SAVE_FAILED")
```

- `error_response(status, message, exc=None, event=None, *, code=None)` sends `{"error":
  message, "code": code}`. It writes the exception to ONE server log line. It never puts the
  exception text in the response.
- `code=` is in SDK 8.8.0 and later. On older versions, leave it out.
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
| 403 | `forbidden` (+ `capability`) | The person does not hold the capability | "You do not have access to ..." |
| 403 | `reauth` | The sign-in is too old for a step-up capability | Ask to sign in again |
| 403 | `NOT_A_MEMBER` | The person has no role in this organisation | Say "ask an admin to invite you" |
| 403 | `MEMBERSHIP_SUSPENDED` | The person's access is suspended | Say "ask an admin to restore it" |
| 503 | `capabilities_unavailable` | The access check could not run now | "Try again" |
| 400 | `TENANT_REQUIRED`, `TENANT_INVALID`, `TENANT_MISMATCH` | The organisation header is missing or bad | Choose an organisation |

A refusal body is `{"code": ..., "error": ...}`. The `error` text is written for the person.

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

@log_handler           # one structured line for each request
def handler(event, context):
    logger.info("order shipped: %s", order_id)
```

- Log ids and counts. Never log a secret, a token, a password or a whole request body.
- Log an exception type and your own sentence. The text of an exception can hold an address or
  a value.
