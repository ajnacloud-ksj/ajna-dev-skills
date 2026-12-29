# App structure

Source: the backend template (`src/`, `ajna.manifest.json`) and `ajna_cloud.app`,
`ajna_cloud.config`.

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

## The app name: `APP_PREFIX`

The platform gives the app its name as the environment value `APP_PREFIX`. The app reads it and
never writes it. The template reads it in `src/config/app_prefix.py` and raises
`AppPrefixMissing` when it is not set. The auth handlers need it:
`make_auth_handlers(app_prefix=app_prefix())`.

## The manifest: `ajna.manifest.json`

The manifest declares what acts without a signed-in person. See
[jobs-and-seed.md](jobs-and-seed.md).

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

A service user `level` is `job`, `event` or `public`.

## Dependencies

- `requirements.txt` holds only the app's own packages. The base image has the SDK and its
  common stack (FastAPI, PyJWT, requests, jinja2). Do not list them again.
- Never call cloud storage or a cloud SDK directly. Use the storage routes of the SDK.
- `requirements-dev.txt` holds the test tools (pytest and others).
