# Ajna developer skills: index for agents

This repository holds skills for AI agents that help developers build Ajna apps. Each skill is
one folder under `skills/` with a `SKILL.md` file and, for details, a `references/` folder.
Read the `SKILL.md` of the matching skill before you change code. Open a reference file only
when the task needs it.

| Task | Read |
|---|---|
| Backend code: routes, sign-in, organisations, data reads and writes, capabilities, secrets, files, mail, jobs, errors, field changes | [skills/ajna-app-backend/SKILL.md](skills/ajna-app-backend/SKILL.md) |
| UI code: pages, forms, the API client, sign-in and sign-out, branding, loading, empty and error states | [skills/ajna-app-ui/SKILL.md](skills/ajna-app-ui/SKILL.md) |
| Tests: backend pytest, UI Vitest, CI checks, local runs | [skills/ajna-app-testing/SKILL.md](skills/ajna-app-testing/SKILL.md) |
| Branches, commits and pull requests | [skills/ajna-pull-requests/SKILL.md](skills/ajna-pull-requests/SKILL.md) |
| Run the app on your computer, test data, your own values, send a change for review | `ibex --help`, `ibex more`, `ibex migrate --help`; when your ibex has `ibex skills`, the ibex skill |

Each `SKILL.md` names, in its front matter, the lowest SDK version it applies to (`min_sdk`).
The app pins its SDK version in the `BASE_IMAGE` line of `docker-compose.local.yml`.

When a skill and the code of the app disagree, trust the code.
