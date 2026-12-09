# Changelog

## 0.3.1 - 2026-12-09

### Added

- `-v` as a short form of `--version`.

### Changed

- Conflict resolution no longer depends on your git config. While a PR is
  resolved, git runs with `merge.conflictStyle=zdiff3` (conflict markers
  show the base version), `rerere.enabled=true` (a resolution is replayed,
  unstaged, when the same conflict comes back) and
  `mergetool.keepBackup=false`. This also applies to `git mergetool` and
  the `s` shell. Your `merge.tool` is still used.

## 0.3.0 - 2026-12-09

### Added

- `--version` prints the installed version. A copy run from a git checkout
  prints `dev`.

## 0.2.2 - 2026-12-09

### Added

- Homebrew formulas for each version: `brew install gh-update-stack@X.Y.Z`
  installs that version next to the latest one, without linking it onto
  `PATH`. Formulas install from the release tarballs.

## 0.2.1 - 2026-12-09

### Changed

- The script is split into one function per step, called from a short
  `main`. Behavior and output are unchanged.

## 0.2.0 - 2026-12-09

### Added

- Conflict preview. Before asking for confirmation, the updates are merged
  locally with `git merge-tree`, bottom to top, and the files each PR will
  conflict on are listed. Each simulated merge becomes the base of the next
  PR, so conflicts that only appear after a lower PR is updated are shown
  too. Needs a checkout of the repository; nothing is pushed.
- Interactive resolution. When `gh pr update-branch` fails, the base is
  merged into the PR branch in a temporary worktree outside your checkout,
  with a `[m]ergetool [s]hell [c]ontinue [a]bort` menu. `c` refuses to
  commit while files are unmerged, changes are unstaged or conflict markers
  are left. The merge is committed with git's default message and
  `# Conflicts:` list, then pushed after confirmation (skipped with `-y`),
  never forced. A rejected push keeps the worktree. Without a terminal, or
  outside a checkout, a failed update still stops the run.
- The checkout's remote is found even when it still uses a renamed
  repository's old name.

## 0.1.0 - 2026-12-09

### Added

- Update every PR in a stack with its base branch, bottom to top, using
  `gh pr update-branch`.
- Targets: a PR number or URL (the stack up to that PR) or a stack number
  or URL (every open PR in the stack).
- Shows how far each PR is behind, using one GraphQL query, and asks for
  confirmation (`-y` to skip). `-R` picks the repository.
- Waits until each PR is no longer behind its base before updating the
  next one. Stops at the first failed update.
