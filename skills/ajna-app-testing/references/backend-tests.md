# Backend tests: fixtures and what to test

Part of the `ajna-app-testing` skill. Read only the section that you need (grep its heading).
The SDK test helpers (`person_db`, `role_name_hits`) are in the backend skill's
[sdk-config.md](../../ajna-app-backend/references/sdk-config.md#19-test-helpers-and-the-capability-menu).

## The fixtures of the template

`tests/conftest.py` gives:

| Name | What it is |
|---|---|
| `FakeIbexDB` | An in-memory data client: `write`, `query` (with `eq` filters, `limit`, `offset`), `update`, `delete`. It has no `upsert`, `hard_delete` or `count`. Its `query`, `update` and `delete` do not apply a filter that is not `eq`. Such a filter matches every row, so a test can pass by accident. Job and seed tests need their own stricter fake |
| `ROLES` | Role name to capabilities, made with `base_capabilities(...)` plus the app capabilities |
| `ctx(db, role, tenant_id="acme", fresh=True)` | The handler context of a person who holds `role` in `tenant_id` |
| `event(method, body, path_params, query_params, headers, tenant_id, signed_in, fresh)` | A request: `X-Tenant-ID`, a verified person, a recent sign-in |
| `mock_cognito_pool()`, `access_token()` | For the auth route tests: real signed tokens against a test key |

`ctx` uses the SDK helper `person_db`. It stands in for the data service's answer for the
signed-in person: the role name and the capability list.

```python
from ajna_cloud.testing import person_db

db = person_db("acme", "order_editor", ["scope.read", "app.orders.write"])
resp = create_order(event, {"db": db})
```

`person_db(..., base=FakeIbexDB())` sends the data calls to the fake. `auth_time` is the sign-in
time for step-up checks: `int(time.time())` means "signed in now"; `None` proves the `reauth`
refusal.

When you add an app capability, add it to `APP_CAPABILITIES` and to the starter roles in
`ROLES`, so that `admin` and `owner` hold it, as on the platform.

## What to test for each handler

Use the template's `tests/test_items.py` as the model.

1. **The capability.** A role with the capability passes. Each role without it gets 403
   `forbidden` with the capability name, and nothing is written.

   ```python
   @pytest.mark.parametrize("role", ["viewer", "member"])
   def test_create_item_forbidden_without_the_capability(role):
       # tests/test_items.py has these imports:
       #   import json, pytest
       #   from src.handlers.items import create_item
       #   from tests.conftest import FakeIbexDB, ctx, event, ITEM_PAYLOAD
       db = FakeIbexDB()
       resp = create_item(event(body=ITEM_PAYLOAD), ctx(db, role))
       assert resp["statusCode"] == 403
       body = json.loads(resp["body"])
       assert body["code"] == "forbidden" and body["capability"] == "app.items.write"
       assert db._tables == {}
   ```

2. **No session.** `event(..., signed_in=False)` gets 401.
3. **Every role with `scope.read` can read.** Loop over the roles and expect 200.
4. **Validation.** A missing required field gets 400, and the message names the field.
5. **A failed read is not an empty list.** Make a fake whose `query` returns
   `{"success": False, "error": "..."}`. Expect an error status (500 or 502), not 200 with `[]`.
6. **A failed write is a failure.** Make `write` or `update` return `success: False`. Expect an
   error status, and no success message.
7. **The write pattern.** Record the calls of the fake. Expect one `write` call for many rows,
   and `update` (not `write`) for a change of fields.

   ```python
   class _RecordingDB(FakeIbexDB):
       def __init__(self):
           super().__init__()
           self.writes = []

       def write(self, table, records, **kw):
           self.writes.append((table, len(records)))
           return super().write(table, records, **kw)
   ```

8. **The cache.** A read that decides a write passes `use_cache=False`. Assert the keyword on
   the recorded call.
9. **Step-up.** For a step-up capability (for example `settings.write`), `ctx(db, "admin",
   fresh=False)` gets 403 `reauth`.
10. **No error text leaks.** Make the fake raise an exception with a secret-like text. Assert
    that the response body does not contain it.

## Seed and job tests

- **Seed idempotency.** Run `seed_defaults(db, {})` two times on one fake. Expect one row.
- **Seed fails loud.** A fake whose `query` returns `success: False` makes the seed raise.
- **Job failure raises.** A refused `hard_delete` (or write) makes the job function raise.
- **The manifest.** The template's `tests/test_manifest.py` keeps `ajna.manifest.json`, the
  service user names and the `@scheduled` jobs in step. Add each new job and table there.

## Guard tests worth keeping

- `role_name_hits(src) == []` (SDK 8.5.0 and later): no code decides with a role name.
- The template's tests for the app prefix, the routes and the token-only rule. Keep them when
  you rename the example entity.
