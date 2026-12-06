---
name: git-workflow
description: Team git conventions - branch naming, Conventional Commits, small commits, worktrees for parallel work, PR contents, and forbidden operations. Use before creating branches, committing, or preparing a pull request.
---

# Git workflow

## Branches

| Branch | Purpose | Owner |
|---|---|---|
| `main` | Always releasable. Changed only with human approval | human / project-manager |
| `feat/TASK-###-short-name` | One task | the assigned engineer |
| `fix/BUG-###-short-name` | Bug fix | software-developer |
| `docs/...` `ci/...` `chore/...` | Docs, pipeline, housekeeping | documentation-specialist, devops-engineer |

Always branch from up-to-date `main`, unless the task names another base branch.

## Commits

Use Conventional Commits and put the task id in the body:

```
feat(auth): add password reset endpoint

Implements STORY-007 / TASK-031.
```

Types: `feat`, `fix`, `test`, `docs`, `refactor`, `perf`, `build`, `ci`, `chore`.

Keep commits small and coherent. Run the tests before each commit.

## Parallel work

Tasks whose files overlap must run one after another. Independent tasks may run in separate worktrees:

```bash
git worktree add ../wt-TASK-031 -b feat/TASK-031-login-form
```

Shared files (contracts, lockfiles, migrations) are changed in a dedicated task, never in parallel.

## Pull requests

The PR body contains: the linked story/task ids, a summary from the hand-off note, how it was tested, the review verdict and QA report links, and the risks.

## Never

- `git push --force` to a shared branch, or rewriting history someone else owns.
- Committing secrets, `.env` files, large binaries or generated build output.
- Pushing to `main` or tagging a release without explicit human approval.
- Using `--no-verify` to skip hooks.
