# SDK API reference for app code

The functions and routes of the `ajna-cloud` SDK that an app uses, with signature, parameters,
return value, the lowest SDK version and one example. Checked against SDK 8.12.1.

Use these pages in place of the SDK's source code. Do not read, search or copy the installed
SDK source. If these pages do not answer your question, ask the maintainers.

"8.3.0" means: in SDK 8.3.0 and later (the lowest version that these skills support). Read your
version with `grep BASE_IMAGE docker-compose.local.yml`.

This page is an index. Open only the file of your topic, and read only its section.

| Section | File |
|---|---|
| 1. App and routing (`Router`, `create_lambda_app`, `make_tenant_db_factory`) | [sdk-app.md](sdk-app.md#1-app-and-routing) |
| 2. Capabilities and roles (`require`, `can`, `held`, `roles`, step-up, `Registry`) | [sdk-auth.md](sdk-auth.md#2-capabilities-and-roles) |
| 3. Organisation of the request (`request_tenant`, `tenant_of`) | [sdk-auth.md](sdk-auth.md#3-organisation-of-the-request) |
| 4. Responses and errors (`respond`, `error_response`, `CallerError`, `record_failed`) | [sdk-auth.md](sdk-auth.md#4-responses-and-errors) |
| 5. The data client `context["db"]` (reads, writes, audit, files, sequences) | [sdk-data.md](sdk-data.md#5-the-data-client-contextdb) |
| 6. Filters and pages (`eq`..., `paginate`, `filters_from_qs`) | [sdk-data.md](sdk-data.md#6-filters-and-pages) |
| 7. The CRUD factory (`make_crud_handlers`) | [sdk-crud.md](sdk-crud.md#7-the-crud-factory) |
| 8. Plugin hooks and events (`Lifecycle`, `PluginReject`, `emit_event`) | [sdk-crud.md](sdk-crud.md#8-plugin-hooks-and-events) |
| 9. Async jobs (`submit_async_job`, `make_async_handlers`) | [sdk-jobs.md](sdk-jobs.md#9-async-jobs) |
| 10. Secrets and config (`get_secret`, `put_secret`, `get_config`) | [sdk-config.md](sdk-config.md#10-secrets-and-config) |
| 11. Files (`make_storage_handlers`, signed addresses) | [sdk-config.md](sdk-config.md#11-files) |
| 12. Mail and notifications (`NotifyContext`, `mail_senders`) | [sdk-config.md](sdk-config.md#12-mail-and-notifications) |
| 13. Scheduled jobs, seed, schedules and actions | [sdk-jobs.md](sdk-jobs.md#13-scheduled-jobs-seed-schedules-and-actions) |
| 14. The manifest (`ajna.manifest.json`) | [sdk-jobs.md](sdk-jobs.md#14-the-manifest) |
| 15. Webhooks (`receive_webhook`, verifiers, the inbox row) | [sdk-jobs.md](sdk-jobs.md#15-webhooks) |
| 16. SDK route maps and handler factories (people, audit, export, import) | [sdk-app.md](sdk-app.md#16-sdk-route-maps-and-handler-factories) |
| 17. Request helpers (`parse_body`, `int_param`, `get_user_id`) | [sdk-app.md](sdk-app.md#17-request-helpers) |
| 18. Logs (`logger`, `log_handler`) | [sdk-app.md](sdk-app.md#18-logs) |
| 19. Test helpers and the capability menu (`person_db`, `capability_gen`) | [sdk-config.md](sdk-config.md#19-test-helpers-and-the-capability-menu) |
| 20. Field changes (`add_columns`) | [sdk-data.md](sdk-data.md#20-field-changes) |
| 21. Not for app code | [sdk-app.md](sdk-app.md#21-not-for-app-code) |
