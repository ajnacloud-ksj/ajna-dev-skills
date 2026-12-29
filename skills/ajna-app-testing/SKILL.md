---
name: ajna-app-testing
description: Write and run the tests of an Ajna app, backend (pytest with the template's fake data client and the SDK's person_db helper) and UI (Vitest, type check, lint, build). Covers what to test for each handler (capabilities, sign-in, validation, failed reads, write patterns, seed and jobs), the CI checks (capability menu, schema gate), and running tests locally first. Use it when you add or change app code, before a pull request, or when an app test or CI check fails.
metadata:
  min_sdk: "8.3.0"
  checked_sdk: "8.11.0"
---

# Ajna app testing

Source: the backend template (`tests/conftest.py`, `tests/test_items.py`, `ci/test.sh`,
`pyproject.toml`), the UI template (`package.json`, `src/**/*.test.ts(x)`), and
`ajna_cloud.testing`.

Write the test first. Run it and see it fail. Then write the code. Run the tests on your
computer before you push.

## Backend tests: how they run

- The tests use pytest. `pyproject.toml` sets `testpaths = ["tests"]` and
  `pythonpath = ["src"]`.
- The tests need the `ajna-cloud` SDK at the version that the app pins. The app pins it in
  ONE place: the `BASE_IMAGE` line of `docker-compose.local.yml`
  (`ajna-lambda-base:py312-X.Y.Z`). CI reads the version from that line.
- The SDK is not on public PyPI. Never `pip install ajna-cloud` from pypi.org: a package with
  that name there is not the SDK. Run the tests where the SDK is installed (the app's backend
  container). Run `ibex --help` and `ibex more` for the commands on your computer. A later
  ibex release adds `ibex skills`, which installs the ibex skill.
- CI runs `ci/test.sh`. It does these checks in this order:
  1. the capability menu: `python -m ajna_cloud.capability_gen src --table-prefix app_
     --schemas src/schemas --out capabilities.generated.json --check`;
  2. the schema gate: `python ci/schema_compat.py --base-ref <base branch>`;
  3. `python -m pytest tests -q`;
  4. a check that at least one test ran. Skips alone do not fail the job.
- The tests must never reach a real cloud account. CI sets dummy cloud settings.
- A test that needs no SDK and no app code (for example a check of `dev.sh` or a CI file) has
  the marker `@pytest.mark.no_sdk`.

## The fixtures of the template

`tests/conftest.py` gives:

| Name | What it is |
|---|---|
| `FakeIbexDB` | An in-memory data client: `write`, `query` (with `eq` filters, `limit`, `offset`), `update`, `delete` |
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
       db = FakeIbexDB()
       resp = create_item(event(body=ITEM_PAYLOAD), ctx(db, role))
       assert resp["statusCode"] == 403
       body = json.loads(resp["body"])
       assert body["code"] == "forbidden" and body["capability"] == "app.items.write"
       assert db._tables == {}
   ```

2. **No session.** `event(..., signed_in=False)` gets 401.
3. **Every role that may read can read.** Loop over the roles and expect 200.
4. **Validation.** A missing required field gets 400, and the message names the field.
5. **A failed read is not an empty list.** Make a fake whose `query` returns
   `{"success": False, "error": "..."}`. Expect an error status (500 or 502), not 200 with `[]`.
6. **A failed write is a failure.** Make `write` or `update` return `success: False`. Expect an
   error status, and no success message.
7. **The write pattern.** Record the calls of the fake. Expect ONE `write` call for many rows,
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

- `role_name_hits(src) == []` (SDK 8.6.0 and later): no code decides with a role name.
- The template's tests for the app prefix, the routes and the token-only rule. Keep them when
  you rename the example entity.

## UI tests

The UI uses Vitest. Test files sit next to the code (`*.test.ts`, `*.test.tsx`).

| Command | Must pass before a pull request |
|---|---|
| `npm test` | Unit tests (`vitest run`) |
| `npm run typecheck` | `tsc -b` |
| `npm run lint` | ESLint |
| `npm run build` | Type check and production build |

What to test in the UI:

- Pure helpers (payload conversion, URL building, the API base): plain unit tests, as
  `src/lib/api-base.test.ts` does.
- Capability gates: a control shows only with the capability, and `RequireCapability` shows
  the "no access" text without it (see `src/features/auth/capability-gates.test.tsx`).
- Error mapping: each refusal code gives its sentence (see `src/lib/api.refusal.test.ts`).
- States: a failed query shows the error, not the empty state.

Session, CORS, sign-out and routing changes also need a check in a real browser against the
running app, with the console and the network panel open.

## Local first

1. Run the tests of the files that you changed.
2. Run the whole suite of the repository.
3. Run the capability menu check and the schema gate (backend), or typecheck, lint and build
   (UI).
4. Push only when all of them pass. A red CI run does not block a merge by itself. Reviewers
   must not merge on red.
