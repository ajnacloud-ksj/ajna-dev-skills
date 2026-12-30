---
name: ajna-pull-requests
description: 'Use this whenever you create a branch, a commit or a pull request in an Ajna app repository, or run `ibex work` or `ibex pr`. It covers the base branch (integration-develop, else develop) and the shared branches. It covers Conventional Commit titles, exactly one type label and Closes #N. It also covers the checks before a push and the steps after the merge. Use it when the "PR guards" check fails. Not for writing or fixing tests: use ajna-app-testing.'
metadata:
  min_sdk: "any"
---

# Ajna pull requests

The flow: **issue, then a branch of your own, then a pull request, then a review and a merge.**

New words (organisation, door, capability, data branch and others) are in the
[glossary](../ajna-start-here/references/glossary.md).

## Where to look

Read only the section in the row, not the whole file. Find it with `grep -n "<heading>" <file>`.

| Task | Read |
|---|---|
| The base branch; make your branch | [section 2](#2-the-base-branch-and-your-own-branch) |
| A push is refused ("protected branch hook declined") | [section 2](#2-the-base-branch-and-your-own-branch) |
| What `ibex pr` does; add `Closes #N` | [section 4](#4-ibex-pr) |
| The PR title | [section 5](#5-title-conventional-commits-checked-by-ci) |
| The type label | [section 6](#6-exactly-one-type-label-checked-by-ci) |
| The description | [section 7](#7-the-description) |
| Checks before a push | [section 9](#9-before-you-push) |
| Review and merge | [section 10](#10-review-and-merge) |
| After the merge: what deploys | [section 11](#11-after-the-merge) |
| The "PR guards" check fails | [PR guards](#when-the-pr-guards-check-fails) |
| A base image move | [`ajna-start-here`](../ajna-start-here/references/setup.md#which-base-image-sdk-version-to-use) |
| Tests fail | [`ajna-app-testing`](../ajna-app-testing/SKILL.md#where-to-look) |

## 1. Start from an issue

Each change starts as an issue. The issue form has a type: Feature, Bug, Tech debt or Chore.
The form adds the type label itself.

## 2. The base branch and your own branch

- **The base branch** is `integration-develop` when the repository has it, else `develop`.
  This is the ibex CLI's own rule. Your branch starts from the base, and the pull request goes
  back into it.
- **Shared branches:** `main`, `develop`, `integration-develop`, `integration-main`. Never
  commit to them, never push to them, never force-push. When a push to one of them is refused
  ("protected branch hook declined"), do not try `main` or `--force`: move the commit to a branch
  of your own and open a pull request.
- **Make your branch with ibex** (it picks the base):

  ```bash
  ibex work fix/the-label
  ```

  Or with git (use `develop` when the repository has no `integration-develop`):

  ```bash
  git fetch origin
  git switch -c feat/order-export origin/integration-develop
  ```

- Use a short branch name with the type as its first part (`feat/...`, `fix/...`, `docs/...`).
- Do not branch off another feature branch. Do not open a pull request into another pull
  request's branch.

## 3. Push to the app repository, not to a fork

Push your branch to the app repository itself. The test workflow runs only for a pull request
whose branch is in the same repository: a pull request from a fork gets no test run. If you
cannot push to the app repository, ask an admin of your organisation (the Portal's Developers
page gives developers their access).

## 4. `ibex pr`

`ibex pr` does these steps for each repository of the app that has commits on your branch:

1. It refuses while work is not committed (`git add -A`, then `git commit`). Then it runs
   `ibex check` (ibex 0.17.0 and later; `ibex pr --no-check` skips it). See the
   `ajna-app-testing` skill for `ibex check`.
2. It pushes your branch to the app repository (`git push --set-upstream origin <branch>`).
3. It opens a pull request into the base branch with your title. ibex accepts fewer titles
   than CI, so a title that ibex accepts always passes CI: the type is one of `feat`, `fix`, `perf`, `docs`, `refactor`, `test`, `chore`,
   `build`, `ci`; a scope is `[a-z0-9-]+`; the text has at least 3 characters and does not start
   with an upper-case letter or a space. (`style`, `release` and `revert` pass CI but not
   `ibex pr`.)
4. It adds one label from the title type: `feat` gives `feature`, `fix` gives `bug`, `docs` gives
   `docs`, every other type gives `chore`.
5. The body lists your commits (and the field migrations of the change, if any).

`ibex pr` does not add `Closes #N`, so add it after:

```bash
gh pr edit <number> --body "$(gh pr view <number> --json body -q .body)

Closes #123"
```

To change the label (for example to `tech-debt` for a refactor):

```bash
gh pr edit <number> --remove-label chore --add-label tech-debt
```

## 5. Title: Conventional Commits (checked by CI)

The PR guards accept this pattern:

```
^(feat|fix|chore|docs|refactor|test|ci|perf|build|style|release|revert)(\([^)]+\))?!?: .+
```

Examples:

- `feat(orders): add csv export`
- `fix(items): keep custom fields on update`
- `refactor: move table names into config/tables.py`
- `feat(api)!: rename the status field` (`!` marks a breaking change)

The title is important: with a squash merge, the title becomes the commit message, and the version
number comes from it. Write the summary in the imperative ("add", not "added"). Start the text
with a lower-case letter: `ibex pr` requires it.

Commits on the branch follow the same form. The UI template checks each commit message with
commitlint (`@commitlint/config-conventional`) in a git hook.

## 6. Exactly one type label (checked by CI)

Add exactly one of these labels: `feature`, `bug`, `tech-debt`, `docs`, `chore`.

| Title type | Usual label |
|---|---|
| `feat` | `feature` |
| `fix` | `bug` |
| `refactor`, `perf` | `tech-debt` (ibex gives `chore`; change it if you want) |
| `docs` | `docs` |
| `chore`, `ci`, `build`, `test` | `chore` |

The release notes put each pull request in a group by its label. No label, or two labels,
fails the check.

## 7. The description

- `Closes #123` (or `Fixes #123`) for each issue that the pull request closes. The issue closes
  at the merge.
- What changed and why, in a few lines.
- How you tested it: the commands that you ran and their result.
- For a UI change: a screenshot or a short note of what you checked in the browser.
- For a table change: the table file and, if there is one, the migration file.

## 8. Small and focused

- One issue for each pull request. One concern for each pull request.
- Do not mix a refactor with a feature. Do not reformat files that you do not change.
- Keep generated files in step in the same pull request (for example
  `capabilities.generated.json` after a capability change).
- Never commit a secret, a `.env` file or a key. Use `ibex set NAME` for your own values.

## 9. Before you push

- UI: `npm run typecheck`, `npm run lint`, `npm test`, `npm run build`.
- Backend: run `ibex check`, or let `ibex pr` run it. Regenerate
  `capabilities.generated.json` after a capability change. Run `ibex diff` after a table change. CI runs the backend tests, the capability check and the schema gate on
  the pull request.

Push once when your checks pass. Each push starts CI again.

## 10. Review and merge

- Another person reviews and merges. Never merge your own pull request.
- Do not merge on a red check. A red check does not block the merge button by itself.
- Answer each review comment with a change or a reason.

## 11. After the merge

- A merge into `integration-develop` does not deploy anything. Only `develop` deploys to the
  dev system. When the repository has no `integration-develop`, your merge into `develop`
  deploys the dev system.
- When your change is on the dev system, open the app on your organisation's address and check
  it. Ask the maintainers when your change reaches `develop`.
- Production belongs to the platform team. You do not deploy to production.
- Make your next change from the base branch again: `ibex work NAME`.

## When the "PR guards" check fails

| Message | Fix |
|---|---|
| "PR title must follow Conventional Commits" | Edit the title. The check runs again on the edit |
| "Add exactly one type label" | Add one label, or remove the extra one |

The check reads the current title and labels. A new push does not run it again: edit the
title or the labels.
