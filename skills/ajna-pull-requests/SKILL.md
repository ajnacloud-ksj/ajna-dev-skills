---
name: ajna-pull-requests
description: Open and prepare pull requests in Ajna app repositories the way the repository checks require. Covers the branch base (develop), Conventional Commit PR titles, exactly one type label, Closes #N, small focused changes and what to run before a push. Use it when you create a branch, a commit or a pull request in an Ajna app repository, or when the "PR guards" check fails.
metadata:
  min_sdk: "any"
---

# Ajna pull requests

Source: the organisation's PR guards (`.github/workflows/pr-guards.yml` in the UI template),
`.github/release.yml`,
`commitlint.config.js`, `docs/PROCESS.md`, and the organisation's public `CONTRIBUTING.md`.

The flow: **issue, then a pull request against the issue, then a review and a merge into
`develop`.**

## 1. Start from an issue

Each change starts as an issue. The issue form has a type: Feature, Bug, Tech debt or Chore.
The form adds the type label itself.

## 2. Branch off `develop`

```bash
git fetch origin
git switch -c feat/order-export origin/develop
```

- An app repository works on `develop`. Open the pull request into `develop`.
- Do not branch off another feature branch. Do not open a pull request into another pull
  request's branch.
- Use a short branch name with the type as its first part (`feat/...`, `fix/...`).
- The ibex CLI can make the branch and the pull request for you (`ibex work NAME`, `ibex pr`).
  Run `ibex --help` and `ibex more`. A later ibex release adds `ibex skills`.

## 3. Title: Conventional Commits (checked by CI)

The check accepts this pattern:

```
^(feat|fix|chore|docs|refactor|test|ci|perf|build|style|release|revert)(\([^)]+\))?!?: .+
```

Examples:

- `feat(orders): add CSV export`
- `fix(items): keep custom fields on update`
- `refactor: move table names into config/tables.py`
- `feat(api)!: rename the status field` (`!` marks a breaking change)

The title is important: with a squash merge, the title IS the commit message, and the version
number comes from it. Write the summary in the imperative ("add", not "added").

Commits on the branch follow the same form. The UI template checks each commit message with
commitlint (`@commitlint/config-conventional`) in a git hook.

## 4. Exactly one type label (checked by CI)

Add exactly ONE of these labels: `feature`, `bug`, `tech-debt`, `docs`, `chore`.

| Title type | Usual label |
|---|---|
| `feat` | `feature` |
| `fix` | `bug` |
| `refactor`, `perf` | `tech-debt` |
| `docs` | `docs` |
| `chore`, `ci`, `build`, `test` | `chore` |

The release notes put each pull request in a group by its label. No label, or two labels,
fails the check.

## 5. The description

- `Closes #123` (or `Fixes #123`) for each issue that the pull request closes. The issue closes
  at the merge.
- What changed and why, in a few lines.
- How you tested it: the commands that you ran and their result.
- For a UI change: a screenshot or a short note of what you checked in the browser.
- For a table change: the table file and, if there is one, the migration file.

## 6. Small and focused

- One issue for each pull request. One concern for each pull request.
- Do not mix a refactor with a feature. Do not reformat files that you do not change.
- Keep generated files in step in the same pull request (for example
  `capabilities.generated.json` after a capability change).
- Never commit a secret, a `.env` file or a key. Use `ibex set NAME` for your own values.

## 7. Before you push

Backend:

- the tests of the files that you changed, then the whole suite;
- the capability menu check (`capability_gen ... --check`);
- the schema gate when you changed a table file.

UI:

- `npm run typecheck`, `npm run lint`, `npm test`, `npm run build`.

Push once when the checks pass on your computer. Each push starts CI again.

## 8. Review and merge

- Another person reviews and merges. Do not merge your own pull request without a review.
- Do not merge on a red check. A red check does not block the merge button by itself.
- Answer each review comment with a change or a reason.

## When the "PR guards" check fails

| Message | Fix |
|---|---|
| "PR title must follow Conventional Commits" | Edit the title. The check runs again on the edit |
| "Add exactly one type label" | Add one label, or remove the extra one |

The check reads the current title and labels. A new push does not run it again: edit the
title or the labels.
