# 12 — Git Workflow, Branching and Parallel Work

## Branch model (trunk-based with short-lived branches)

- `main`: always releasable. Protected. Only the human (or DevOps after Gate 3) merges into it.
- `feat/TASK-###-short-name`: one branch per task, owned by one engineer agent.
- `fix/BUG-###-short-name`: bug fixes from QA reports.
- `docs/...`, `chore/...`, `ci/...`: DevOps and docs work.

Commits use **Conventional Commits** (`feat:`, `fix:`, `test:`, `docs:`, `ci:`, `refactor:`), and the task id goes in the body. This makes changelog generation easy for DevOps.

## Parallel work with worktrees

When backend and frontend build in parallel, each needs its own checkout so their edits don't collide:

- **Agent-level:** `isolation: worktree` in the agent's frontmatter runs it in a temporary git worktree. Caveat: the worktree is based on the **default branch**, not the session HEAD. The orchestrator must therefore merge approved upstream work (e.g. contracts) into the default branch, or the engineer must check out the right base branch first.
- **Manual:** the orchestrator creates `git worktree add ../wt-TASK-011 -b feat/TASK-011` and passes the path in the delegation message.
- `WorktreeCreate` / `WorktreeRemove` hooks can install dependencies and clean up.

Rule of thumb: parallelise only tasks whose `files` don't overlap. Shared files (contracts, lockfiles) are changed in a dedicated serial task.

## Integration flow per task

1. The engineer commits on `feat/TASK-###` and writes a hand-off note.
2. The architect reviews the diff (`git diff main...feat/TASK-###`) and writes a review verdict.
3. On APPROVE, QA verifies on that branch (or on an integration branch for a whole sprint).
4. DevOps opens a PR (if GitHub is configured). CI must be green.
5. The human merges (Gate 3), or authorises DevOps to merge.

## Pull requests

- The PR body comes from the hand-off note, the review verdict and the QA report links.
- CI (GitHub Actions) runs lint, typecheck, unit, integration and e2e tests.
- Optional: the Claude Code GitHub Action can run the architect's review checklist on every PR, so the human gets a second automated reviewer.

## Guardrails

- `git push --force` denied. `git push`/`git tag` require approval (see [07](07-tools-permissions-and-security.md)).
- No agent rewrites history on a branch it doesn't own.
- Secrets scan before every commit (hook).
