---
name: ajna-start-here
description: 'Use this first for any work in an Ajna app repository. Signs: ajna.manifest.json, an ajna-lambda-base image in docker-compose.local.yml, `from ajna_cloud` imports, or "@ajnacloud/ui" in package.json. Use it on day one and for "how do I start or run the app". Use it for "which SDK or base image do I have" and "what can I change". Use it when you do not know which Ajna skill applies. It covers the ibex CLI, access, the daily loop, branches, versions and the "do not" list.'
metadata:
  min_sdk: "8.3.0"
  checked_sdk: "8.12.1"
---

# Start here: building an Ajna app

Ajna is a platform for business apps that many organisations use. Each app has a Python backend
(`ajna-cloud` SDK, data in IbexDB) and a React UI (`@ajnacloud/ui`).

**These skills are the source of truth.** Do not read, search or copy the SDK's installed source
code, and do not guess from SDK internals. If a skill does not answer, stop and ask the
maintainers (an issue on the app repository or on ajna-dev-skills). The SDK API is in
[the backend skill's reference](../ajna-app-backend/references/sdk-api.md). New words: [glossary](references/glossary.md).

## Where to look

Load the skill, then read only the row that you need (grep its heading).

| Task | Read |
|---|---|
| Backend: tables, data, capabilities, secrets, files, mail, jobs, webhooks | `ajna-app-backend`, its "Where to look" table |
| UI: pages, forms, API calls, sign-in, upload, states, branding, people | `ajna-app-ui` |
| A component of `@ajnacloud/ui`, its props, theming | `ajna-ui-library` |
| Tests | `ajna-app-testing` |
| Branch, commit, pull request, after the merge | `ajna-pull-requests` |
| Features of each version; an app older than the template | [versions.md](references/versions.md#features-by-version) |
| Install, access, loop and rules in full | [setup.md](references/setup.md) |

## Install and sign in

```bash
brew install ajnacloud-ksj/tap/ibex-cli        # Mac. Write the full name: "ibex" alone is another program
uv tool install --python 3.12 ibex-cli          # Linux
gh auth refresh -h github.com -s read:packages
```

An owner or admin of the organisation adds you on the Portal's Developers page. `ibex doctor`
checks the computer and the app. Needs ibex 0.17.0 or later: `ibex upgrade`.

## The daily loop

```bash
ibex login          # sign in and choose your app (and the organisation)
ibex start          # start the app with your test data and open it
ibex work fix/the-label   # a branch of your own (or: ibex status asks what you work on)
ibex status         # what runs, what you changed, what to do next
ibex diff           # what your table changes do to your data and to the dev system
ibex pr             # push your branch and open the pull request
ibex stop           # stop the app; your data stays
```

## Step 0: versions and the base image

`grep BASE_IMAGE docker-compose.local.yml`: the number after `py312-` is the SDK version. For
the newest stable base image, ask `ibex doctor` (row "Newest base image"); never guess it. ibex
never changes the pin. Move it on its own branch (`ibex work chore/base-image`), never inside a
feature change. Do not change the `@ajnacloud/ui` pin yourself. Details:
[setup.md](references/setup.md#which-base-image-sdk-version-to-use).

## Do not

- Touch production, or commit, push or force-push to `main`, `develop`, `integration-develop`, `integration-main`.
- Edit `capabilities.generated.json` by hand, or `src/lib/app-session/`, `ci/`, `.github/`,
  `Dockerfile`, `dev*.sh`, `local_*.py`.
- Call cloud storage directly, or install `ajna-cloud` from public PyPI.
- Commit `.env` files, secrets or keys (use `ibex set NAME`), or merge your own pull request.

Full list: [setup.md](references/setup.md#6-do-not).
