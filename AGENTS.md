# Ajna developer skills: index for agents

This repository holds skills for AI agents that help developers build Ajna apps. Each skill is
one folder with a `SKILL.md` file and, for details, a `references/` folder. In this repository
the folders are under `skills/`. When the skills are installed in an app (for Claude Code),
they are under `.claude/skills/`. The links below use the repository layout: in an app, read
`.claude/skills/<name>/SKILL.md` in place of `skills/<name>/SKILL.md`.
Read the `SKILL.md` of the matching skill before you change code. Open a reference file only
when the task needs it.

**These skills are the source of truth for building on Ajna.** Do not read, search or copy
the SDK's installed source code. If a skill does not answer your question, stop and ask the
maintainers (open an issue on the app repository or on ajna-dev-skills). Do not guess from
SDK internals. The SDK functions that an app uses are in
[skills/ajna-app-backend/references/sdk-api.md](skills/ajna-app-backend/references/sdk-api.md).

## Quick start

1. Install ibex: `brew install ajnacloud-ksj/tap/ibex-cli` (Mac, the full name) or
   `uv tool install --python 3.12 ibex-cli` (Linux).
2. Ask an owner or admin of your organisation to add you on the Portal's Developers page. Run
   `gh auth refresh -h github.com -s read:packages`.
3. `ibex login`, then `ibex start`. Make a branch of your own with `ibex work fix/NAME`.
4. Change the code. Check with `ibex status` and `ibex diff`. Send it with `ibex pr`. Stop with
   `ibex stop`.
5. Read [`skills/ajna-start-here/SKILL.md`](skills/ajna-start-here/SKILL.md) first. It has the
   version check and the list of other skills.

## Do not

- Do not touch production. Work on your test data and the dev system only.
- Do not commit or push to `main`, `develop`, `integration-develop` or `integration-main`. Do not
  force-push.
- Do not change `BASE_IMAGE`, the SDK pin or the `@ajnacloud/ui` pin yourself.
- Do not edit `capabilities.generated.json` by hand. Run the generator.
- Do not edit `src/lib/app-session/`, `ci/`, `.github/`, `Dockerfile`, `dev*.sh` or `local_*.py`.
- Do not call cloud storage directly. Use the storage routes of the SDK.
- Do not install `ajna-cloud` from public PyPI.
- Do not commit `.env` files, secrets or keys. Use `ibex set NAME`.
- Do not merge your own pull request.

## Skills

| Task | Read |
|---|---|
| Day one: install, access, the daily loop, branches, the SDK version check, words | [skills/ajna-start-here/SKILL.md](skills/ajna-start-here/SKILL.md) |
| Backend code: routes, sign-in, organisations, data reads and writes, capabilities, secrets, files, mail, jobs, errors, field changes | [skills/ajna-app-backend/SKILL.md](skills/ajna-app-backend/SKILL.md) |
| UI code: pages, forms, the API client, sign-in and sign-out, branding, loading, empty and error states | [skills/ajna-app-ui/SKILL.md](skills/ajna-app-ui/SKILL.md) |
| Components of the `@ajnacloud/ui` library: which one to use, imports, styles, theme tokens, props and examples for your library version | [skills/ajna-ui-library/SKILL.md](skills/ajna-ui-library/SKILL.md) |
| Tests: backend pytest, UI Vitest, CI checks, local runs | [skills/ajna-app-testing/SKILL.md](skills/ajna-app-testing/SKILL.md) |
| Branches, commits and pull requests | [skills/ajna-pull-requests/SKILL.md](skills/ajna-pull-requests/SKILL.md) |
| Run the app on your computer, test data, your own values, send a change for review | `ibex --help`, `ibex more`, `ibex migrate --help`; when your ibex has `ibex skills`, the ibex skill |

Each `SKILL.md` names, in its front matter, the lowest SDK version it applies to (`min_sdk`).
The app pins its SDK version in the `BASE_IMAGE` line of `docker-compose.local.yml`.
The UI library skill also names the library version it was checked against (`checked_ui`;
this is not a lowest version). The
app pins its library version in `package.json`.

When a skill and the code of the app disagree, trust the app's code (not the SDK's source), and
ask the maintainers.
