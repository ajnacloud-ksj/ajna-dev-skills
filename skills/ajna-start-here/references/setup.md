# Setup, the daily loop, branches and the full rules

The full text behind the short `ajna-start-here` SKILL.md. Read only the section that you need.

## What Ajna is

Ajna is a platform for business apps that many organisations use. Each app has a Python backend
(the `ajna-cloud` SDK, data in IbexDB) and a React UI (the `@ajnacloud/ui` library). The
platform gives sign-in, organisations, roles, data storage, files, mail and scheduled jobs. You
write the app's tables, endpoints and pages.

New words are in the [glossary](glossary.md).

## 1. Install the ibex CLI

ibex runs the app on your computer with your own test data. You need no cloud keys.

```bash
brew install ajnacloud-ksj/tap/ibex-cli        # Mac. Write the full name: "ibex" alone is another program
uv tool install --python 3.12 ibex-cli          # Linux
```

Then type `ibex`. On a new computer it does one thing at a time: Docker, then the GitHub
sign-in, then the Ajna sign-in.

## 2. Get access (before the first start)

- **An owner or admin of the organisation adds you** on the Portal's Developers page. Without it,
  ibex tells you to ask an admin of your organisation.
- **GitHub packages.** The app's base image comes from GitHub's package registry. Give your
  GitHub sign-in the `read:packages` scope:

  ```bash
  gh auth refresh -h github.com -s read:packages
  ```

`ibex doctor` checks the computer and the app, and says what to do.

## 3. The daily loop

```bash
ibex login          # sign in and choose your app (and the organisation)
ibex start          # start the app with your test data and open it
ibex work fix/the-label   # a branch of your own (or: ibex status asks what you work on)
# ... change the code; commit on your branch ...
ibex status         # what runs, what you changed, what to do next
ibex diff           # what your table changes do to your data and to the dev system
ibex pr             # push your branch and open the pull request
ibex stop           # stop the app; your data stays
```

`ibex --help` and `ibex more` list the other commands. `ibex migrate --help` explains field
changes (it is not listed in `ibex more`). The rule for field changes is in the backend
skill's [field-migrations.md](../../ajna-app-backend/references/field-migrations.md#the-rule).
`ibex skills` writes these skills into the app's folder. All of this needs ibex 0.17.0 or
later: `ibex upgrade` gets the newest ibex.

## Which base image (SDK version) to use

The base image carries the SDK, so its tag is the app's SDK version (`py312-X.Y.Z`). Do not
guess the newest one, and do not quote one from memory. Ask ibex:

```bash
ibex doctor    # the row "Newest base image"
ibex status    # says it too when a newer stable image is ready
```

The row says, for example, `This app uses py312-8.12.1. The newest stable base image is
py312-8.13.0`, and names the file and the line to change (`.ajna-sdk-version`,
`docker-compose.local.yml` or `.ajna/dev.toml`). Only `py312-X.Y.Z` tags are stable. ibex never
changes the pin: change it yourself on your own branch (`ibex work chore/base-image`), run the
tests, and send it with `ibex pr`. When ibex cannot reach the registry, the row says so: then
ask the app's maintainers.

## 4. Branches: never commit to the shared branches

The shared branches are `main`, `develop`, `integration-develop` and `integration-main`. Never
commit to them, never push to them, never force-push. Work on a branch of your own
(`feat/...`, `fix/...`). `ibex work NAME` makes it from the correct base. See the
`ajna-pull-requests` skill.

## 6. Do not

- Do not touch production. You work on your test data and the dev system only.
- Do not commit to the shared branches ([section 4](#4-branches-never-commit-to-the-shared-branches)).
- Do not change `BASE_IMAGE` inside a feature change ([section 5](versions.md#5-step-0-of-every-task-read-your-versions)). Do not change the
  `@ajnacloud/ui` pin yourself.
- Do not edit `capabilities.generated.json` by hand. Run the generator.
- Do not edit the shared platform files: `src/lib/app-session/` in the UI (its README says
  so), `ci/`, `.github/`, `Dockerfile`, `dev*.sh` and `local_*.py`.
- Do not call cloud storage directly. Use the storage routes of the SDK.
- Do not install `ajna-cloud` from public PyPI (see the `ajna-app-backend` skill).
- Do not commit `.env` files, secrets or keys. Use `ibex set NAME` for your own values.
- Do not merge your own pull request.

## 7. Which skill next

| Task | Skill |
|---|---|
| Backend: endpoints, tables, data, capabilities, secrets, files, mail, jobs, webhooks | `ajna-app-backend` |
| UI: pages, forms, navigation, API calls, sign-in, upload a photo, states | `ajna-app-ui` |
| Components of `@ajnacloud/ui` | `ajna-ui-library` |
| Tests | `ajna-app-testing` |
| Branch, commit, pull request, after the merge | `ajna-pull-requests` |

When a skill and the code of your app disagree, trust your app's code (never the SDK's source),
and ask the maintainers (open an issue on the app repository).
