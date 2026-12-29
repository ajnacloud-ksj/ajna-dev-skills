# Ajna developer skills

Skills for AI agents (Claude Code, Codex, Cursor and others) that help developers build Ajna apps.

## What is here

| Skill | Use it for |
|---|---|
| [`ajna-app-backend`](skills/ajna-app-backend/SKILL.md) | The Python backend with the `ajna-cloud` SDK: routes, sign-in, organisations, IbexDB reads and writes, capabilities, secrets, files, mail, jobs, errors, field changes |
| [`ajna-app-ui`](skills/ajna-app-ui/SKILL.md) | The React UI with `@ajnacloud/ui`: feature layout, API client, session, branding, honest states |
| [`ajna-app-testing`](skills/ajna-app-testing/SKILL.md) | Backend and UI tests, the CI checks, running tests locally first |
| [`ajna-pull-requests`](skills/ajna-pull-requests/SKILL.md) | Branches, Conventional Commit titles, type labels, `Closes #N` |

Each skill is a folder with a `SKILL.md` (the Claude Code skill format: YAML front matter, then
Markdown) and a `references/` folder for details. Other agents can read the same files as plain
Markdown. [`AGENTS.md`](AGENTS.md) is the index for agents.

The front matter of each `SKILL.md` names the lowest SDK version that the skill applies to
(`metadata.min_sdk`) and the SDK version that it was checked against (`metadata.checked_sdk`).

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
   templates: name the source module or file.
3. Keep each `SKILL.md` under about 300 lines. Put details in `references/`.
4. Write in short, plain sentences: active voice, one instruction for each sentence, "must" and
   "can".
5. If the change needs a later SDK, raise `min_sdk`, or name the version next to the statement.
6. Run the check above. Open a pull request with a Conventional Commit title (for example
   `docs(backend): explain update_if`) and `Closes #N`.
