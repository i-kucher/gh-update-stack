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

## Usage

```bash
gh-update-stack https://github.com/OWNER/REPO/stack/123
gh-update-stack 456          # up to and including PR 456
gh-update-stack --help
```

## Changes

See [CHANGELOG.md](CHANGELOG.md).
