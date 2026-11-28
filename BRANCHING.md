# Branching Strategy

LoanTrack uses a lightweight **Git Flow** model: two long-lived branches plus
short-lived feature branches, with every change merged through a Pull Request.

```mermaid
gitGraph
   commit id: "bootstrap (root)"
   branch develop
   checkout develop
   branch feature/backend-api
   commit id: "backend work"
   checkout develop
   merge feature/backend-api
   branch feature/docker
   commit id: "docker work"
   checkout develop
   merge feature/docker
   checkout main
   merge develop tag: "v1.0.0"
   checkout develop
   branch feature/v1.1-change
   commit id: "v1.1 work"
   checkout develop
   merge feature/v1.1-change
   checkout main
   merge develop tag: "v1.1.0"
```

## Long-lived branches

| Branch    | Purpose                                                    | Who writes to it          |
|-----------|------------------------------------------------------------|---------------------------|
| `main`    | Released, tagged, deployable code. GitHub default branch.  | Only release PRs from `develop` |
| `develop` | Integration branch; always builds and passes tests.        | Only PRs from feature branches  |

## Short-lived branches

Created from `develop`, merged back into `develop` by PR, then deleted.

| Prefix      | Use                                   | Example                      |
|-------------|---------------------------------------|------------------------------|
| `feature/`  | New functionality / milestone stage   | `feature/backend-api`        |
| `fix/`      | Bug fix                               | `fix/readyz-timeout`         |
| `docs/`     | Documentation only                    | `docs/evidence`              |
| `chore/`    | Tooling, config, housekeeping         | `chore/ci-lint`              |

## Rules

1. **No direct commits to `main` or `develop`.** Every change arrives via a PR.
2. One milestone or concern per branch; keep PRs reviewable.
3. A PR is merged only after its verification steps (listed in the PR
   description) have actually been run and their real output recorded.
4. Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/):
   `feat:`, `fix:`, `docs:`, `chore:`, `build:`, `ci:`, `test:`, `refactor:`.
5. Merge feature PRs with a **merge commit** (not squash) so the individual
   commits remain visible in history.

## Release process

1. Open a PR `develop → main` titled `release: vX.Y.Z`.
2. After merge, create an **annotated** tag on `main` and push it:
   ```bash
   git checkout main && git pull
   git tag -a vX.Y.Z -m "LoanTrack vX.Y.Z: <summary>"
   git push origin vX.Y.Z
   ```
   Annotated tags (`-a`) store author, date and message as a real Git object,
   unlike lightweight tags, which are only a pointer.
3. Container images for the release are tagged with the same version
   (`loantrack-backend:X.Y.Z`), linking source and deployed artifact.

Planned releases:

| Tag      | Content                                                         |
|----------|-----------------------------------------------------------------|
| `v1.0.0` | Full three-tier app on Docker Compose and Kubernetes            |
| `v1.1.0` | Small visible feature change used to demonstrate rolling update |

## Bootstrap exception (documented)

The repository started completely empty, so the first commit cannot come from a
PR: a PR needs an existing base branch. The single **root commit** (M0:
`.gitignore`, `.env.example`, docs skeleton) was therefore committed directly on
`develop`. `main` was then created pointing at that same commit, and set as
the GitHub default branch. From that point on, rule 1 applies without exception.
