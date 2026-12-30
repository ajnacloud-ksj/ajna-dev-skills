# Add, rename, convert or retire a field

Checked against SDK 8.12.1 and the app templates. The function signatures are in
[sdk-data.md](sdk-data.md#20-field-changes).

The table files in `src/schemas/*.json` are the truth for each table. db-setup makes the live
tables match them. A schema gate in CI compares your table files with the base branch. It
refuses a removed, renamed or retyped field that has no declared plan.

This page is the one source for field changes. Other skill pages point here.

## The rule

Checked against SDK 8.12.1 and 8.13.0 and ibex 0.17.0.

| Change | What to do |
|---|---|
| Add a field | Add it to the table file, optional or with a default. It is always safe ([below](#add-a-field-always-safe)) |
| Retire a field (the app no longer uses it, the values stay) | `ibex migrate retire TABLE FIELD` writes a `retire_field` file |
| Rename a field, or change its type, in a change that goes to production | Expand and contract, in two pull requests ([next section](#expand-then-contract)) |
| Rename a field on the dev system only | `ibex migrate rename TABLE OLD NEW`, only when a maintainer agrees ([migration files](#rename-convert-retire-migration-files-sdk-8110-and-later)) |
| Remove a field or a table | A plan file in the same folder ([remove](#remove-a-field-or-a-table)) |

Why expand and contract is the rule for a rename or a type change:

- A rename or a conversion file moves the values of every organisation. Today only the dev
  system can do that. The SDK and ibex refuse it for production. After `ibex migrate rename`,
  ibex says: "Production cannot move data yet: keep this change out of main until it can".
- `ibex migrate rename` writes a file only when the app's dev system says that its releases
  prepare the data first. Else it refuses with `MIGRATION_NOT_YET` and writes nothing.
- ibex 0.17.0 does not offer `ibex migrate convert` yet. Keep the old field and add a new
  field beside it.
- Expand and contract works on every SDK version and in every environment.

`ibex diff` says what a change of the table files does to your test data and to the dev system.
It asks the same questions as `ibex migrate`. Run `ibex migrate --help` for the commands (it is
not listed in `ibex more`).

## Expand, then contract

Example: rename `qty` to `quantity` in `app_orders`.

**Pull request 1: expand.**

1. Add `quantity` to `src/schemas/orders.json`, optional (`"required": false`), with the same
   type as `qty`.
2. Double write: each code path that writes `qty` also writes `quantity` with the same value.
3. Read with a fallback: read `quantity`, and use `qty` when `quantity` is empty.

   ```python
   def order_quantity(row: dict):
       value = row.get("quantity")
       return row.get("qty") if value is None else value
   ```

4. Backfill: a one-time job (or an action that a maintainer runs) copies `qty` into `quantity`
   for the rows where `quantity` is empty. Group the rows by value and send one `update` for
   each group with `in_("id", ids)`. Declare the job in `ajna.manifest.json`.
5. Tests for the double write, the fallback read and the backfill.

**Pull request 2: contract** (after pull request 1 is merged into the base branch, and the
backfill ran in every organisation):

1. Remove the writes and the reads of `qty`, and the fallback.
2. Remove `qty` from the table file.
3. Add a plan file `src/schemas/migrations/orders-remove-qty.json`:

   ```json
   {"table": "app_orders", "change": "remove_field", "field": "qty",
    "replaced_by": "quantity",
    "expand":   {"release": "<the release of pull request 1>"},
    "backfill": {"job": "backfill_orders_quantity"},
    "contract": {"release": "<this release>"}}
   ```

   `replaced_by` must exist on the base branch before this pull request, because the schema
   gate compares with the base branch. So the gate refuses a plan in the same pull request that
   adds the new field. `backfill` is exactly one of
   `{"job": "<job name>"}` or `{"none": "<why no data moves>"}`. Ask the maintainers for the
   release numbers.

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

Read [the rule](#the-rule) first: today a rename or a conversion file works on the dev system
only. A migration is a file `src/schemas/migrations/<id>.json`. The `<id>` is 3 to 60 characters of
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

- **SDK 8.11.0:** `write`, `upsert` and `update` remove each retired field of the table from
  the values that you send.
- **From SDK 8.12.0:** they remove a retired field in two cases only: the field moved nowhere
  (`retire_field`), or the values also name its new field. So old and new code can run at the
  same time during the change.

### A table that is new in this change

A table file that the base branch does not have is a new table. The schema gate accepts it with
no plan. To rename a field of it, just change the name in the file: no migration is needed.

## Remove a field or a table

A removal needs a plan file in `src/schemas/migrations/` with `change: remove_field` or
`remove_table`. The schema gate accepts a removal only with its plan. For a rename done by
hand, first add the new field (expand). In a later change, remove the old field with a plan
that names the new field in `replaced_by` (contract). Keep the plan files: they are the record
of each change.

A changed `primary_key` or `url_key` has no plan. Make a new table.
