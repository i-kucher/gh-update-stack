# gh-update-stack

Updates every PR in a GitHub stack with its base branch, bottom to top,
using `gh pr update-branch`.

Before asking, it simulates the updates locally with `git merge-tree` and
lists the files each PR will conflict on. When GitHub cannot update a PR
because of a conflict, it merges the base into a temporary worktree and
offers `[m]ergetool [s]hell [c]ontinue [a]bort`. The merge is committed
with git's default message and conflict list, then pushed without force.

Requires bash 4+, git and `gh`.

## Install

```bash
brew tap i-kucher/gh-update-stack https://github.com/i-kucher/gh-update-stack.git
brew trust i-kucher/gh-update-stack
brew install gh-update-stack
```

Homebrew refuses formulas from a third-party tap until it is trusted.

A specific version installs next to the latest one, without being linked
onto `PATH`:

```bash
brew install gh-update-stack@0.2.0
$(brew --prefix gh-update-stack@0.2.0)/bin/gh-update-stack --help
```

To make it the `gh-update-stack` on `PATH` instead:

```bash
brew unlink gh-update-stack
brew link --force gh-update-stack@0.2.0
```

## Usage

```bash
gh-update-stack https://github.com/OWNER/REPO/stack/123
gh-update-stack 456          # up to and including PR 456
gh-update-stack --help
gh-update-stack --version
```

## Changes

See [CHANGELOG.md](CHANGELOG.md).

## Releasing

1. Add a `## X.Y.Z - date` section to `CHANGELOG.md` and push it to `main`.
2. `git tag -a vX.Y.Z -m vX.Y.Z && git push origin vX.Y.Z`

The `release` workflow creates the GitHub release from that changelog
section and commits `Formula/gh-update-stack@X.Y.Z.rb`. It also updates
`Formula/gh-update-stack.rb` when X.Y.Z is the newest version.
`scripts/formula.sh X.Y.Z` does the formula part locally.
