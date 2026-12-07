# Git (generated from policies/git/POLICY.md – do not edit)

- GR-GIT-001 MUST: A commit subject and a pull request title follow Conventional Commits with the issue number after the colon: `<type>[(scope)][!]: #<issue> <description>`.

  ```text
  # Incorrect
  Fixed login bug
  fix(auth): reject expired refresh tokens (#42)
  # Correct
  fix(auth): #42 reject expired refresh tokens
  ```

- GR-GIT-002 SHOULD: A commit made with an AI agent ends with a `Co-Authored-By:` trailer naming the agent.

  ```text
  # Incorrect
  feat(api): add formula versions (#57)
  # Correct
  feat(api): add formula versions (#57)

  Co-Authored-By: Claude <noreply@anthropic.com>
  ```

- GR-GIT-003 MUST: A work branch is named `<type>/<issue>-<slug>`: type is one of `feat`, `fix`, `chore`, `docs`, `refactor`, `spike`, `hotfix`, `sync`; the issue number is not padded; the slug is lowercase kebab-case, and a version in it keeps its dots (`chore/204-release-v0.2.0`). A sync branch is `sync/<issue>-core-vX.Y.Z` (core ADR-0064).

  ```text
  # Incorrect
  feature/042_Formula-Versions
  # Correct
  feat/42-formula-versions
  ```

- GR-GIT-004 MUST: Changes reach `main` and `develop` only through a merged pull request. The one exception is their creation: the first push of a new repository creates both (`docs/runbooks/bootstrap.md`, core ADR-0042); the `pre-push` hook refuses every later push to them.

  ```bash
  # Incorrect
  git push origin HEAD:develop
  # Correct
  git push origin feat/42-formula-versions   # then open a pull request
  ```

- GR-GIT-005 MUST: A pull request merges only when its head contains the current tip of its base branch and its checks on that head are green. The release pull request `develop → main` may instead hold the base tip's content: merging the base tip into the head gives the head's tree (core ADR-0066).

  ```text
  # Incorrect
  PR #57: head is 3 commits behind develop, checks green on the old head -> merge
  # Correct
  PR #57: branch updated with develop, checks green on the new head -> merge
  PR #12 develop -> main: main ahead only by its release merge commit, merge gives develop's tree, checks green on develop -> merge
  ```

- GR-GIT-006 SHOULD: A `spike/` branch is never merged; only its outcome (ADR or requirement) lands through a separate branch.

  ```text
  # Incorrect
  merge spike/14-claude-target into develop
  # Correct
  docs/23-adr-claude-target with the ADR from spike/14-claude-target
  ```
