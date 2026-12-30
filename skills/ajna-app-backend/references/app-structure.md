# App structure

Checked against SDK 8.12.1 and the app templates. The function signatures are in
[sdk-app.md](sdk-app.md).

## App layout

The backend template has this layout (`{{app-name}}` is your app's name):

```
ajna.manifest.json         service users, their tables and ops, declared jobs
capabilities.generated.json  the capability menu (generated, checked in CI)
src/
  app.py                   the Router and create_lambda_app (the entry point)
  capabilities.py          app capability labels and starter roles (Registry)
  seed.py                  default rows for each new organisation (idempotent)
  config/
    settings.py            app settings (BaseConfig / BaseSettings)
    tables.py              table names: TABLE_PREFIX = "app_", physical names
    service_users.py       names of the declared service users
    app_prefix.py          reads APP_PREFIX (set by the platform)
  handlers/                one module for each area (items.py is the example entity)
  schemas/<table>.json     one table file for each table ("fields": {...})
  schemas/migrations/      field migrations and schema-gate plans
tests/                     pytest; conftest.py has FakeIbexDB, ctx() and event()
```

## The entry point: `src/app.py`

`src/app.py` builds one `Router` and gives it to `create_lambda_app`. The result,
`lambda_handler`, is the entry point of the backend.

```python
from ajna_cloud import create_lambda_app, Router, make_database_admin_handlers
from ajna_cloud.app import make_tenant_db_factory
from src.config.settings import settings
from src.config.tables import TABLE_PREFIX, ESSENTIAL_TABLES, SCHEMA_DIR
from src.config.service_users import SEED_USER
from src.seed import seed_defaults

_db_admin = make_database_admin_handlers(
    essential_tables=ESSENTIAL_TABLES,
    table_prefix=TABLE_PREFIX,
    confirm_token='DELETE_{{APP_NAME}}',
    schemas_dir=SCHEMA_DIR,
    seed_fn=seed_defaults,          # runs as a one-shot job, as SEED_USER
    seed_service_user=SEED_USER,
)

router = Router({...})

lambda_handler = create_lambda_app(
    router=router,
    settings=settings,
    schema_dir=SCHEMA_DIR,
    service_name='{{app-name}}',
    db_factory=make_tenant_db_factory(settings),
    db_admin=_db_admin,
)
```

The handler context that each handler gets has these keys:

| Key | What it is |
|---|---|
| `db` | The data client of the signed-in person in the request's organisation |
| `schemas` | The table files of `schema_dir`, keyed by table name |
| `settings` | The resolved config object (your `AppConfig`) |
| `auth` | The verified person (`user_id`, `email`), when there is a session |
| `scheduled_job` | Set when the scheduler started the request |

Also import each module that registers a `@scheduled` job in `src/app.py`. The import does the
registration (the template imports `src.handlers.housekeeping` for this).

## Settings: `src/config/settings.py`

Declare only the fields of your app. The SDK's `BaseConfig` has the common fields.

```python
import os
from dataclasses import dataclass
from ajna_cloud.config import BaseConfig, BaseSettings


@dataclass
class AppConfig(BaseConfig):
    feature_items_crud: bool = True


class Settings(BaseSettings):
    ConfigClass = AppConfig

    def _load(self) -> AppConfig:
        cfg = AppConfig.from_env()
        cfg.feature_items_crud = os.environ.get('FEATURE_ITEMS_CRUD', 'true').lower() == 'true'
        return cfg


settings = Settings()
```

For a value that you set per environment, read it with `get_config(name, default)` (see
[secrets-files-mail.md](secrets-files-mail.md)).

## Table names: `src/config/tables.py`

- Each table file `src/schemas/<name>.json` is one table. The logical name is the file stem
  (`items`).
- The physical name has the prefix `app_` (`app_items`). Data calls (`db.query`, `db.write`)
  use the physical name.
- `ESSENTIAL_TABLES` is the list of table files. db-setup creates each table.
- A capability's `tables=` and the manifest's `tables` use the physical name.

```python
TABLE_PREFIX = 'app_'

def physical(name: str) -> str:
    return name if name.startswith(TABLE_PREFIX) else f'{TABLE_PREFIX}{name}'

ITEMS = 'items'                 # logical: for SDK factories that take table_prefix
ITEM_TABLE = physical(ITEMS)    # physical: for db.* calls
```

## Table files: `src/schemas/<name>.json`

```json
{
    "fields": {
        "id": {"type": "string", "required": true},
        "name": {"type": "string", "required": true},
        "quantity": {"type": "integer", "required": false},
        "price": {"type": "float", "required": false},
        "custom_fields": {
            "type": "map",
            "key_type": "string",
            "value_type": {"type": "string"},
            "required": false
        },
        "created_at": {"type": "string", "required": true},
        "updated_at": {"type": "string", "required": false}
    }
}
```

- Every table has an `id` string field.
- A new field must be optional or have a default. A new required field with no default has no
  plan in the schema gate.
- To remove, rename or change the type of a field, read
  [field-migrations.md](field-migrations.md). The schema gate in CI refuses an undeclared
  change.

## Add an entity (the usual task)

Rename the template's `items` example, or copy its pattern. Do these steps in this order:

1. Add the table file `src/schemas/<name>.json`. Each field has a `type`. The SDK discovers
   the table from the file name and creates it at db-setup.
2. Add the names in `src/config/tables.py`, next to the `ITEMS` lines:

   ```python
   ORDERS = 'orders'                # logical name: the schema file stem
   ORDER_TABLE = physical(ORDERS)   # physical name: 'app_orders', for db.* calls
   ```
3. Declare the write capability in `src/capabilities.py`:

   ```python
   registry.capability("app.orders.write", "Change orders", tables=["app_orders"])
   ```

   `tables=` holds the physical name (`app_orders`, not `orders`), because the data service
   checks the capability against that name.
4. Write the handlers in a new file `src/handlers/orders.py`. For plain CRUD, use the SDK
   factory, as the template's `src/handlers/items.py` does:

   ```python
   """Orders: schema CRUD. Reads need scope.read; writes need app.orders.write."""
   import json
   import os

   from ajna_cloud import make_crud_handlers, require
   from src.config.tables import TABLE_PREFIX, ORDERS

   _SCHEMA_PATH = os.path.join(os.path.dirname(__file__), '..', 'schemas', f'{ORDERS}.json')
   with open(_SCHEMA_PATH) as _f:
       # write_capability: the CRUD checks the same capability on each write.
       _ORDER_SCHEMA = {**json.load(_f), 'write_capability': 'app.orders.write'}

   _crud = make_crud_handlers(table_prefix=TABLE_PREFIX, schemas={ORDERS: _ORDER_SCHEMA})

   list_orders  = require("scope.read")(_crud.list(ORDERS))
   get_order    = require("scope.read")(_crud.get(ORDERS, id_param="order_id"))
   create_order = require("app.orders.write")(_crud.create(ORDERS))
   update_order = require("app.orders.write")(_crud.update(ORDERS, id_param="order_id"))
   delete_order = require("app.orders.write")(_crud.delete(ORDERS, id_param="order_id"))
   ```

5. Add the routes to the `Router` that `src/app.py` already has. Do not replace the Router: it
   also holds the health, sign-in, admin and storage routes.

   ```python
   # src/app.py: add 'orders' to the handler imports
   from src.handlers import health, items, admin, storage, audit, auth, field_config, people, orders

   router = Router({
       # ... keep every existing route ...
       ('GET',    '/v1/orders'):             orders.list_orders,
       ('POST',   '/v1/orders'):             orders.create_order,
       ('GET',    '/v1/orders/{order_id}'):  orders.get_order,
       ('PUT',    '/v1/orders/{order_id}'):  orders.update_order,
       ('DELETE', '/v1/orders/{order_id}'):  orders.delete_order,
   })
   ```
6. Regenerate the capability menu:

   ```bash
   python -m ajna_cloud.capability_gen src --table-prefix app_ --schemas src/schemas \
       --out capabilities.generated.json
   ```

   CI runs the same command with `--check`. It fails on a check with no label, a label with no
   check, or a stale file. Never edit `capabilities.generated.json` by hand.
   The SDK is not on your computer: run the command in the app's base image with `docker run`
   (the exact command is in [sdk-config.md](sdk-config.md#the-capability-menu-generator-830)).
   If you cannot, push: the CI check names what is wrong.
7. Write tests first. See the `ajna-app-testing` skill.

## The app name: `APP_PREFIX`

The platform gives the app its name as the environment value `APP_PREFIX`. The app reads it and
never writes it. The template reads it in `src/config/app_prefix.py` and raises
`AppPrefixMissing` when it is not set. The auth handlers need it:
`make_auth_handlers(app_prefix=app_prefix())`.

## The manifest: `ajna.manifest.json`

The manifest declares what acts without a signed-in person. See
[jobs-and-seed.md](jobs-and-seed.md). The example below is shortened: the template's file also
has the `app-events` user (level `event`, table `app_webhook_inbox`) and `"platform_ops": []`.

```json
{
  "app": "{{app-name}}",
  "version": 1,
  "service_users": [
    {"name": "app-jobs", "level": "job", "tables": ["app_webhook_inbox"],
     "ops": ["QUERY"], "hard_delete": ["app_webhook_inbox"]},
    {"name": "app-seed", "level": "job", "tables": ["app_tenant_config"],
     "ops": ["QUERY", "UPSERT"]}
  ],
  "public": {},
  "jobs": [
    {"kind": "scheduled", "name": "nightly-housekeeping", "schedule": "15 3 * * *",
     "service_user": "app-jobs"},
    {"kind": "seed", "service_user": "app-seed"}
  ]
}
```

A service user `level` is `job`, `event` or `public`. The rules of `ops` are in
[jobs-and-seed.md](jobs-and-seed.md#the-operations-of-a-service-user).

## Dependencies

- `requirements.txt` holds only the app's own packages. The base image has the SDK and its
  common stack (FastAPI, PyJWT, requests, jinja2). Do not list them again.
- Never call cloud storage or a cloud SDK directly. Use the storage routes of the SDK.
- `requirements-dev.txt` holds the test tools (pytest and others).
