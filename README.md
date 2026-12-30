# Ajna developer skills

Skills for AI agents (Claude Code, Codex, Cursor and others) that help developers build Ajna apps.

**These skills are the source of truth for building on Ajna.** Do not read, search or copy
the SDK's installed source code. If a skill does not answer your question, stop and ask the
maintainers (open an issue on the app repository or on ajna-dev-skills). Do not guess from
SDK internals. The SDK functions that an app uses are in
[`skills/ajna-app-backend/references/sdk-api.md`](skills/ajna-app-backend/references/sdk-api.md).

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

## What is here

| Skill | Use it for |
|---|---|
| [`ajna-start-here`](skills/ajna-start-here/SKILL.md) | Day one: what Ajna is, ibex install, access, the daily loop, shared branches, the SDK version check, the glossary |
| [`ajna-app-backend`](skills/ajna-app-backend/SKILL.md) | The Python backend with the `ajna-cloud` SDK: routes, sign-in, organisations, IbexDB reads and writes, capabilities, secrets, files, mail, jobs, errors, field changes |
| [`ajna-app-ui`](skills/ajna-app-ui/SKILL.md) | The React UI with `@ajnacloud/ui`: feature layout, API client, session, branding, honest states |
| [`ajna-ui-library`](skills/ajna-ui-library/SKILL.md) | The `@ajnacloud/ui` component library: which component for which job, imports, styles, theme tokens, the sign-in and organisation modules that an app uses, and where to read the props |
| [`ajna-app-testing`](skills/ajna-app-testing/SKILL.md) | Backend and UI tests, the CI checks, running tests locally first |
| [`ajna-pull-requests`](skills/ajna-pull-requests/SKILL.md) | Branches, Conventional Commit titles, type labels, `Closes #N` |

Each skill is a folder with a `SKILL.md` (the Claude Code skill format: YAML front matter, then
Markdown) and a `references/` folder for details. Other agents can read the same files as plain
Markdown. [`AGENTS.md`](AGENTS.md) is the index for agents.

The front matter of each `SKILL.md` names the lowest SDK version that the skill applies to
(`metadata.min_sdk`) and the SDK version that it was checked against (`metadata.checked_sdk`).
The `ajna-ui-library` skill names the library version that it was checked against
(`metadata.checked_ui`). `min_sdk` is the LOWEST version a skill applies to; `checked_sdk` and
`checked_ui` are the versions it was checked against.

The ibex CLI will have its own skill, written by ibex from its own command list. These skills
only point to it. Until your ibex has it, use `ibex --help`, `ibex more` and
`ibex migrate --help` (the last one is not listed in `ibex more`).

## Install

### Claude Code (works today)

Add this repository as a plugin marketplace, then install the plugin:

```
/plugin marketplace add ajnacloud-ksj/ajna-dev-skills
/plugin install ajna-dev-skills@ajna-dev-skills
```

### Other agents (Codex, Cursor and others)

Copy `AGENTS.md` and the `skills/` folder into your app folder, or point your agent to them.
Each `SKILL.md` is plain Markdown with YAML front matter.

### With the ibex CLI (a later ibex release)

When your ibex has `ibex skills`, run it in the folder of your app. It writes the skills for
your agents into the app folder (`AGENTS.md`, `CLAUDE.md` and `.claude/skills/`,
`.cursor/rules/`), inside a marked block only. The released ibex does not have this command
yet.

## This repository is public

Everything here is public. It holds only what an app developer needs to write, run and test app
code. It must never hold:

- account ids, keys, tokens, passwords or other secrets;
- email addresses or names of people;
- internal host names, or anything about platform operations, platform releases, deployment
  internals or operator screens.

`tests/test_skills.py` checks the front matter of each skill and scans every file for patterns
of private content. Run it before each commit:

```bash
python3 -m unittest discover -s tests -v
```

If you are not sure that a fact is public, leave it out.

## Propose a change

1. Open an issue that names the skill and the problem (a wrong statement, a missing topic).
2. Make a branch off `main` and change the skill. Ground each statement in the SDK or the app
   templates. Keep the sources out of the skill text: an agent must not be sent into the SDK
   source. Write the facts (signatures, answers, versions) in the skill.
3. Keep each `SKILL.md` under about 300 lines. Put details in `references/`.
4. Write in short, plain sentences: active voice, one instruction for each sentence, "must" and
   "can".
5. If the change needs a later SDK, raise `min_sdk`, or name the version next to the statement.
6. Run the check above. Open a pull request with a Conventional Commit title (for example
   `docs(backend): explain update_if`) and `Closes #N`.

## Running the eval cases

Each skill has test cases in `skills/<skill>/evals/` (the `claude plugin eval` layout). A case
starts from the Ajna app templates plus its own `files/`. Some cases also need UI files built
from the UI template, which is not public: set `AJNA_UI_TEMPLATE` to a local checkout of
`ajna-app-ui-template` (main) before a case's `place-files.sh` runs. `tools/ui_fixture.py`
builds those files.
