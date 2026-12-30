---
name: ajna-app-testing
description: 'Use this whenever you add or change code in an Ajna app, or a test fails. It covers backend pytest (the template fake data client, person_db), `ibex check`, and the UI Vitest, type check, lint and build. Use it for "how do I run the tests" and "pytest cannot import ajna_cloud". Use it for a red capability-menu or schema-gate check, and for what to test in a handler or a job. Not for branches, PR titles, labels or the PR guards check: use ajna-pull-requests.'
metadata:
  min_sdk: "8.3.0"
  checked_sdk: "8.12.1"
---

# Ajna app testing

Write the test first. Run it and see it fail. Then write the code. Run the tests on your
computer before you push. New words are in the
[glossary](../ajna-start-here/references/glossary.md).

## Where to look

Read only the section in the row, not the whole file (grep its heading).

| Task | Read |
|---|---|
| Fixtures: `FakeIbexDB`, `ROLES`, `ctx`, `event`, `person_db` | [backend-tests.md](references/backend-tests.md#the-fixtures-of-the-template) |
| Tests for a handler (capability, 401, 403, validation, failed reads) | [backend-tests.md](references/backend-tests.md#what-to-test-for-each-handler) |
| Seed, job and manifest tests | [backend-tests.md](references/backend-tests.md#seed-and-job-tests) |
| Guard tests (`role_name_hits`) | [backend-tests.md](references/backend-tests.md#guard-tests-worth-keeping) |
| UI tests: Vitest, type check, lint, build | [ui-tests.md](references/ui-tests.md#commands-and-what-to-test) |
| SDK test helpers (`person_db`, `set_trusted_auth`) | [sdk-config.md](../ajna-app-backend/references/sdk-config.md#19-test-helpers-and-the-capability-menu) |
| A red capability menu check | [capability_gen](../ajna-app-backend/references/sdk-config.md#the-capability-menu-generator-830) |
| A red schema gate | [field-migrations.md](../ajna-app-backend/references/field-migrations.md#the-rule) |

## Backend tests: how they run

- The tests use pytest. `pyproject.toml` sets `testpaths = ["tests"]` and
  `pythonpath = ["src"]`.
- The tests need the `ajna-cloud` SDK at the version that the app pins. The app pins it in
  one place, the `BASE_IMAGE` line of `docker-compose.local.yml`
  (`ajna-lambda-base:py312-X.Y.Z`), and CI reads the version from that line.
- "pytest cannot import ajna_cloud" on your computer is expected: the SDK is not installed
  there. Do not install it from PyPI (see the `ajna-app-backend` skill, ground rule 1).
- **Where the backend tests run** (this is the one description of `ibex check`; other skills
  point here): CI runs them on each pull request (`ci/test.sh`, below). On your computer,
  `ibex check` (ibex 0.17.0 and later) runs the tests of your change in containers with no
  network (`ibex check --all`: every test). `ibex pr` runs it first, and `ibex pr --no-check`
  skips it (GitHub still runs every test). An older ibex has no test command: get a newer
  ibex with `ibex upgrade`. Do not install the SDK from another place.
- The UI tests run on your computer with `npm test` (see [ui-tests.md](references/ui-tests.md)).
- CI runs `ci/test.sh`. It does these checks in this order:
  1. the capability menu: `python -m ajna_cloud.capability_gen src --table-prefix app_
     --schemas src/schemas --out capabilities.generated.json --check`;
  2. the schema gate: `python ci/schema_compat.py --base-ref <base branch>`;
  3. `python -m pytest tests -q`;
  4. a check that at least one test ran. Skips alone do not fail the job.
- The tests must never reach a real cloud account. CI sets dummy cloud settings.
- A test that needs no SDK and no app code (for example a check of `dev.sh` or a CI file) has
  the marker `@pytest.mark.no_sdk`.

## What to test, in short

For each handler (the model is `tests/test_items.py`): the capability (403 `forbidden`, nothing
written), no session (401), every role with `scope.read` reads, validation (400 names the
field), a failed read is not an empty list, a failed write is a failure, one `write` call for
many rows, `use_cache=False` on a read that decides a write, step-up (403 `reauth`), and no
error text leaks. The `FakeIbexDB` filter matches every row for a filter that is not `eq`, so a
test can pass by accident. When you add an app capability, add it to `APP_CAPABILITIES` and to
the starter roles in `ROLES`. Examples:
[backend-tests.md](references/backend-tests.md#what-to-test-for-each-handler).

```python
from ajna_cloud.testing import person_db

db = person_db("acme", "order_editor", ["scope.read", "app.orders.write"])
resp = create_order(event, {"db": db})
```

## Local first

1. UI: run `npm test`, `npm run typecheck`, `npm run lint` and `npm run build`.
2. Backend: run `ibex check` (see "Backend tests: how they run"). Then read the CI result of
   your pull request, and fix each failure before you ask for a review.
3. After a capability change, regenerate `capabilities.generated.json` (the command is in the
   `ajna-app-backend` skill).
4. Push only when all of them pass. A red CI run does not block a merge by itself. Reviewers
   must not merge on red.
