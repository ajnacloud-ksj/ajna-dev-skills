# Versions: step 0 of every task, and the features of each version

Read only the section that you need. The base image choice is in
[setup.md](setup.md#which-base-image-sdk-version-to-use).

## 5. Step 0 of every task: read your versions

```bash
grep BASE_IMAGE docker-compose.local.yml
# BASE_IMAGE: ghcr.io/ajnacloud-ksj/ajna-lambda-base:py312-8.12.1   -> SDK 8.12.1
```

The number after `py312-` is the SDK version of the backend. The app template pins 8.12.1
today. Do not raise the pin inside a feature change: a base image move is its own branch and
pull request (see [Which base image](setup.md#which-base-image-sdk-version-to-use)), so that a reviewer can see its effect alone.

For the UI, read the `@ajnacloud/ui` line in `package.json`. The UI template pins the npm
version `"0.1.0-beta.40"`. If your app is older than the template, the line can be a release
file address that ends in `ajnacloud-ui-0.1.0-beta.NN.tgz` (that means 0.1.0-beta.NN). Do not
change the UI pin yourself: ask the maintainers.

### Features by version

| Feature | Needs |
|---|---|
| Capabilities (`require`, `can`, `Registry`), token-only data client, `ajna.manifest.json` jobs, storage routes, `put_secret` | SDK 8.3.0 |
| `roles()`, `ajna_cloud.testing.role_name_hits`, `person_db(roles=...)` | SDK 8.5.0 |
| `error_response(..., code=...)`, `CallerError`; `error_response` never sends the exception text | SDK 8.8.0 |
| Field migration files (`rename_field`, `convert_field`, `retire_field`). Read the rule in [field-migrations.md](../../ajna-app-backend/references/field-migrations.md#the-rule) first | SDK 8.11.0 |
| `@ajnacloud/ui/session` | UI library 0.1.0-beta.12 (the first tagged release) |
| `@ajnacloud/ui/capabilities` | UI library 0.1.0-beta.19 |
| `@ajnacloud/ui/branding` | UI library 0.1.0-beta.39 |

Other version notes are next to their topic in the backend skill. If your app is older than the
template, its pin can be lower than a feature needs. Then:

1. Do not use the feature in this change.
2. Use the older way that the skill names (for example, `error_response` without `exc` and
   `code=` below SDK 8.8.0).
3. If no older way exists, write in the pull request (or an issue) that the change needs SDK
   X.Y.Z, and ask the maintainers to move the app's SDK.
