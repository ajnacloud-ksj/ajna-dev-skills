# Glossary

| Word | Meaning |
|---|---|
| **Organisation** | A customer that uses the app. One deployed app serves many organisations. |
| **Tenant** | The SDK's word for an organisation. `tenant_id` is the organisation's short name (its slug). |
| **Workspace** | The word that some messages show for an organisation ("Choose a workspace to continue"). Same thing. |
| **Door** | An address of the app for one organisation: `<organisation>.<app address>`. The page on a door sends that organisation in `X-Tenant-ID`. The bare app address has no organisation. |
| **Scope** | Where a person holds a role: the platform, an organisation, or one app in an organisation. |
| **Capability** | A named permission, for example `scope.read`, `data.write` or `app.orders.write`. Code checks capabilities, never role names. |
| **Role** | A set of capabilities. Base roles: `viewer`, `member`, `admin`, `owner`. An organisation can make more roles for an app (a base role plus app capabilities). |
| **Starter role** | A role that the app offers (in `src/capabilities.py`). The platform copies it into each organisation. |
| **Step-up** | Some capabilities (for example `settings.write`) need a recent sign-in, within one hour by default (from SDK 8.8.3 the platform can set the window). Else the answer is 403 `reauth`. |
| **Service user** | The actor of work that no person starts: a scheduled job, the seed, a webhook receiver. Declared in `ajna.manifest.json`. |
| **Manifest** | `ajna.manifest.json`: the app's service users, their tables and operations, and its jobs. The data service enforces it. |
| **Seed** | The default rows that each organisation starts with. `src/seed.py`. It runs as a one-shot job after each deploy and each new organisation. |
| **db-setup** | The step that creates and changes the tables from the table files, then runs the seed. |
| **Table file** | `src/schemas/<name>.json`: the fields and types of one table. The truth for the table. |
| **Schema gate** | A CI check that compares your table files with the base branch. It refuses a removed, renamed or retyped field without a plan. |
| **Data branch** | Your own test data on the dev system. Nobody else sees it. `ibex reset` empties it. |
| **Dev system** | The shared development deployment. The `develop` branch deploys to it. |
| **IbexDB** | The platform's data store. The app reaches it only through `context["db"]`. |
| **Physical table name** | The table name with the prefix `app_` (`app_orders`). Data calls use it. |
| **Snapshot** | Each write call makes one new version of the table. Many small writes make many snapshots and slow writes. |
