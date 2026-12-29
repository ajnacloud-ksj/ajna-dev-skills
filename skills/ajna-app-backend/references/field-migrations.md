# Add, rename, convert or retire a field

Source: `ajna_cloud.field_migrations` (SDK 8.11.0 and later), `ajna_cloud.ibex.add_columns`,
the template's `src/schemas/migrations/README.md`, and the ibex CLI README.

The table files in `src/schemas/*.json` are the truth for each table. db-setup makes the live
tables match them. A schema gate in CI compares your table files with the base branch. It
refuses a removed, renamed or retyped field that has no declared plan.

Use the ibex CLI for these changes on your computer. `ibex diff` says what a change of the table
files does to your test data and to the dev system. `ibex migrate rename|convert|retire` writes
the migration file. Run `ibex migrate --help` for the commands and their current limits (it
is not listed in `ibex more`). A later ibex release adds `ibex skills` with the ibex skill.

## Add a field (always safe)

1. Add the field to the table file. Make it optional, or give it a default.
2. db-setup adds the column. The change is additive and keeps all rows. The old rows have no
   value in the new column.
3. Write code that accepts rows without the new value.

`db.add_columns(table, schema)` is the same additive change in code. It is idempotent and it
does not touch existing columns.

A new required field with no default has no plan. Add it as optional first. Fill the old rows.
Then make it required with a `tighten_field` plan.

## Rename, convert, retire: migration files (SDK 8.11.0 and later)

A migration is a file `src/schemas/migrations/<id>.json`. The `<id>` is 3 to 60 characters of
`a-z`, `0-9` and `-`.

```json
{"table": "app_orders", "change": "rename_field", "field": "qty", "to": "quantity"}
```

```json
{"table": "app_orders", "change": "convert_field", "field": "weight_text", "to": "weight",
 "as": "number", "on_invalid": "stop"}
```

```json
{"table": "app_orders", "change": "retire_field", "field": "old_note"}
```

| Change | What it does |
|---|---|
| `rename_field` | Copies the values of `field` into `to`. `to` has the same type |
| `convert_field` | Converts the values of `field` into `to` with the type `as` |
| `retire_field` | The app no longer uses `field`. The values stay. Nothing moves |

`as` is one of `number`, `integer`, `string`, `boolean`, `date`, `datetime`. The table file
type of `to` must match: `number` takes `number`, `float` or `double`; `integer` takes `integer`
or `long`; `datetime` takes `timestamp`. `on_invalid` is `stop` or `empty`.

### Rules that the check enforces

- The table must be `app_<name>` and must have a table file.
- The old field stays in the table file with `"retired": true`.
- The new field (`to`) is in the table file and is not retired.
- A rename keeps the same type. A new type is a `convert_field`.
- If the old field has a `read_capability`, the new field needs one too.
- One field has one migration only. Two migrations cannot write into one new field.
- A field marked `"retired": true` that no migration names is an error.
- Never edit a released migration file. Its content is hashed. A changed file fails with
  `MIGRATION_CHANGED`. Make a new migration with a new id.

### What the SDK does with a retired field

From SDK 8.11.0, `write`, `upsert` and `update` remove a retired field from the values that you
send in two cases: the field moved nowhere (`retire_field`), or the values also name its new
field. So old and new code can run at the same time during the change.

### Where it runs

A rename or a conversion moves the values of every organisation. Today it works on the dev
system only. The SDK and the CLI refuse it for production with a message that says so. Until
your app can use it everywhere, add the new field beside the old one (expand), fill it, and
remove the old field in a later change (contract).

## Remove a field or a table

A removal needs a plan file in `src/schemas/migrations/` with `change: remove_field` or
`remove_table`. The schema gate accepts a removal only with its plan. For a rename done by
hand, first add the new field (expand). In a later change, remove the old field with a plan
that names the new field in `replaced_by` (contract). Keep the plan files: they are the record
of each change.

A changed `primary_key` or `url_key` has no plan. Make a new table.
