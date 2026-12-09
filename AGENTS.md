# AGENTS.md

Instructions for AI coding agents working in this repository. Humans: see
[README.md](README.md).

## What this is

`gh-update-stack` is one bash script that updates every PR in a GitHub
stack with its base branch, bottom to top, through `gh pr update-branch`.
It previews conflicts locally with `git merge-tree` before asking, and when
GitHub cannot update a PR it lets the user resolve the merge in a temporary
worktree, then pushes it. It is distributed as a Homebrew tap: this repo
is the tap.

## Layout

- `gh-update-stack`: the whole tool. One function per step; `main` at the
  bottom lists them in the order they run. Steps share state through global
  variables, and each step's comment says which ones it sets.
- `Formula/`: Homebrew formulas. `gh-update-stack.rb` is the latest
  version, `gh-update-stack@X.Y.Z.rb` one per release (`keg_only`).
- `scripts/formula.sh X.Y.Z`: generates the formulas from the release
  tarball of `vX.Y.Z`.
- `.github/workflows/release.yml`: on a `vX.Y.Z` tag push, creates the
  GitHub release from that version's `CHANGELOG.md` section and commits
  the formulas to `main`.
- `CHANGELOG.md`: one section per release; the release notes come from it.
- `tests/`: behavior tests against a fake GitHub, run by
  `.github/workflows/test.yml`.
- The script's `VERSION=dev` line is replaced with the release version by
  the formula at install time.

## Rules

### Script behavior

- Never force-push and never touch the user's checkout, its branch or its
  working tree. Local merges happen in a detached worktree under `$TMPDIR`,
  removed on success, abort and signals (`trap`). Only a rejected push
  keeps it, and says where.
- Nothing is pushed without a confirmation unless `-y` was given.
- The conflict preview pushes nothing; the commits `git merge-tree` and
  `git commit-tree` write stay unreferenced.
- Prompts read `/dev/tty`, not stdin. Without a terminal, every prompt and
  every failed update must stop the run with an error, as in 0.1.0.
- Commands that can page or prompt (`git log`, `git commit`, `mergetool`)
  run with `--no-pager` or with `/dev/tty` as stdin, so they never block on
  a hidden pager.
- Merge commits use git's default message, `Merge branch '<base>' into
  <head>`, plus the `# Conflicts:` list.
- Keep the output format stable. Colors only when stdout is a terminal.
- Bash 4.2 or newer (associative arrays, `declare -g`, `${x,,}`). macOS
  `/bin/bash` 3.2 is not supported; the formula rewrites the shebang to
  Homebrew's bash.
- Dependencies are `bash`, `git` and `gh` only. Use `gh api` for GitHub
  calls.

### Formulas and releases

- Do not hand-edit `Formula/*.rb`. Change `scripts/formula.sh`, then
  regenerate every version: `for v in $(git tag | sed 's/^v//'); do
  scripts/formula.sh "$v"; done`.
- `brew style Formula/*.rb` must report no offenses.
- Do not create releases or tags by hand outside the release steps in the
  README: add the `CHANGELOG.md` section, push it, push the tag. The
  workflow fails when the section is missing.
- Never move or delete a pushed tag. Formulas pin each tarball's
  `sha256`, so a changed tag breaks installs of that version.
- Versions follow semver. A user-visible change needs a changelog entry;
  repo-only changes (CI, docs, this file) do not.

### Commits and privacy

The repo is public, and anything pushed stays on GitHub even after a
force-push.

- Commit as `Ihor Kucher <213421706+i-kucher@users.noreply.github.com>`.
- Keep out personal data, private emails, internal hostnames or repo
  names, and secrets.
- If something private gets pushed, stop and tell the owner.

## Checking a change

Run the tests before pushing a script change:

```bash
python3 -m unittest discover -s tests
```

They need bash 4.2 or newer (`TEST_BASH=/path/to/bash` to pick one), git
2.38 or newer and Python 3.10 or newer, nothing else. Each test runs the
script in a pseudo-terminal against a fake GitHub: a local bare repo as the
remote and a `gh` stub on `PATH`. The `test` workflow runs them on every
push and pull request.

A behavior change needs a test in `tests/test_gh_update_stack.py`. Never
test against real PRs: every update pushes and triggers CI. To see a real
stack, run the script and answer `n` at the confirmation; that pushes
nothing.

## Writing style

Docs, changelog and commit messages: short sentences, plain words, no
bold for emphasis, no em dashes, no marketing adjectives.
