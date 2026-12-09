"""Behavior tests for gh-update-stack.

Each test runs the real script against a fake GitHub: a local bare repo
(acme/widgets) as the remote and a `gh` stub on PATH that answers from it.
Interactive tests run the script in a pseudo-terminal, so its prompts read
/dev/tty as they do for a user, and wait for each prompt before answering.

The stack is two PRs, both conflicting with an update from master:

    master  f.txt=f-m  h.txt=h-m
    #1 a -> master    f.txt=f-a              conflicts on f.txt
    #2 b -> a         h.txt=h-b              conflicts on h.txt only once
                                             master has come through #1

Run: python3 -m unittest discover -s tests
"""

import os
import pty
import re
import select
import shutil
import signal
import subprocess
import tempfile
import textwrap
import time
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "gh-update-stack"
ANSI = re.compile(r"\x1b\[[0-9;]*m")

FAKE_GH = """\
#!/usr/bin/env bash
G="git --git-dir={remote}"
behind() {{ $G rev-list --count "$2..$1"; }}
case "$1 $2" in
  "api repos/{{owner}}/{{repo}}") printf 'acme/widgets\\tmaster\\n' ;;
  "pr list") printf '1\\ta\\tmaster\\tfalse\\tfalse\\tPR one\\n2\\tb\\ta\\ttrue\\tfalse\\tPR two\\n' ;;
  "api graphql") printf '%s\\t%s\\n' "$(behind master a)" "$(behind a b)" ;;
  "api repos/acme/widgets/compare/"*)
    r=${{2#repos/acme/widgets/compare/}}; behind "${{r%...*}}" "${{r#*...}}" ;;
  "api repos/{{owner}}/{{repo}}/stacks/7") echo 2 ;;
  "pr update-branch")
    if [[ $3 == 1 ]]; then head=a base=master; else head=b base=a; fi
    tree=$($G merge-tree --write-tree "$head" "$base") \\
      || {{ echo "GraphQL: merge conflict between base and head"; exit 1; }}
    commit=$($G commit-tree "$tree" -p "$head" -p "$base" -m "Merge branch '$base' into $head")
    $G update-ref "refs/heads/$head" "$commit" ;;
  *) echo "fake gh: unexpected $*" >&2; exit 9 ;;
esac
"""


def find_bash() -> str:
    for bash in (os.environ.get("TEST_BASH"), shutil.which("bash")):
        if not bash:
            continue
        out = subprocess.run(
            [bash, "-c", "echo $((BASH_VERSINFO[0] * 100 + BASH_VERSINFO[1]))"],
            capture_output=True, text=True,
        ).stdout.strip()
        if out and int(out) >= 402:
            return bash
    raise unittest.SkipTest("needs bash 4.2 or newer (set TEST_BASH)")


class Term:
    """The script running in a pseudo-terminal."""

    def __init__(self, argv: list[str], env: dict[str, str], cwd: Path) -> None:
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            os.chdir(cwd)
            os.execve(argv[0], argv, env)
        self.out = ""
        self.pos = 0
        self.code: int | None = None

    def _read(self, timeout: float) -> bool:
        if not select.select([self.fd], [], [], timeout)[0]:
            return True
        try:
            data = os.read(self.fd, 4096)
        except OSError:  # Linux: EIO once the child has exited
            data = b""
        if not data:
            return False
        self.out += ANSI.sub("", data.decode(errors="replace")).replace("\r", "")
        return True

    def expect(self, text: str, timeout: float = 20) -> None:
        deadline = time.monotonic() + timeout
        while (i := self.out.find(text, self.pos)) < 0:
            left = deadline - time.monotonic()
            if left <= 0 or not self._read(min(left, 0.5)):
                raise AssertionError(f"did not see {text!r}; output:\n{self.out}")
        self.pos = i + len(text)

    def send(self, line: str) -> None:
        os.write(self.fd, (line + "\n").encode())

    def wait(self, timeout: float = 30) -> int:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline and self._read(0.5):
            pass
        _, status = os.waitpid(self.pid, 0)
        os.close(self.fd)
        self.code = os.waitstatus_to_exitcode(status)
        return self.code


class GhUpdateStackTest(unittest.TestCase):
    def setUp(self) -> None:
        self.bash = find_bash()
        self.tmp = Path(tempfile.mkdtemp(prefix="gus-test-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.remote = self.tmp / "srv/acme/widgets.git"
        self.work = self.tmp / "work"
        self.scratch = self.tmp / "scratch"
        self.scratch.mkdir()
        bin_dir = self.tmp / "bin"
        bin_dir.mkdir()
        (bin_dir / "gh").write_text(FAKE_GH.format(remote=self.remote))
        (bin_dir / "gh").chmod(0o755)
        self.env = {
            "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
            "HOME": str(self.tmp),
            "TMPDIR": str(self.scratch),
            "SHELL": "/bin/sh",
            "TERM": "dumb",
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
            "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com",
        }
        self._make_repos()

    def git(self, *args: str, cwd: Path | None = None) -> str:
        return subprocess.run(
            ["git", *args], cwd=cwd or self.work, env=self.env,
            check=True, capture_output=True, text=True,
        ).stdout.strip()

    def remote_git(self, *args: str) -> str:
        return self.git(f"--git-dir={self.remote}", *args, cwd=self.tmp)

    def _make_repos(self) -> None:
        self.remote.parent.mkdir(parents=True)
        self.git("init", "-q", "--bare", "-b", "master", str(self.remote), cwd=self.tmp)
        self.git("clone", "-q", str(self.remote), str(self.work), cwd=self.tmp)

        def commit(branch: str, files: dict[str, str], new: bool = False) -> None:
            if self.git("symbolic-ref", "--short", "HEAD") != branch:
                self.git("checkout", "-q", *(["-b"] if new else []), branch)
            for name, content in files.items():
                (self.work / name).write_text(content + "\n")
            self.git("add", ".")
            self.git("commit", "-qm", branch)
            self.git("push", "-q", "origin", branch)

        commit("master", {"f.txt": "f1", "h.txt": "h1"})
        commit("a", {"f.txt": "f-a"}, new=True)
        commit("b", {"h.txt": "h-b"}, new=True)
        commit("master", {"f.txt": "f-m", "h.txt": "h-m"})
        self.git("checkout", "-q", "a")
        self.start_refs = self.refs()

    def refs(self) -> dict[str, str]:
        return {b: self.remote_git("rev-parse", b) for b in ("master", "a", "b")}

    def run_plain(self, *args: str) -> subprocess.CompletedProcess[str]:
        """Without a terminal: stdin from /dev/null and no controlling tty."""
        return subprocess.run(
            [self.bash, str(SCRIPT), *args], cwd=self.work, env=self.env,
            stdin=subprocess.DEVNULL, capture_output=True, text=True,
            start_new_session=True, timeout=60,
        )

    def term(self, *args: str) -> Term:
        t = Term([self.bash, str(SCRIPT), *args], self.env, self.work)
        self.addCleanup(lambda: t.code is None and os.kill(t.pid, signal.SIGKILL))
        return t

    def assert_cleaned_up(self) -> None:
        self.assertEqual(len(self.git("worktree", "list").splitlines()), 1)
        self.assertEqual(list(self.scratch.iterdir()), [])

    def resolve_in_shell(self, t: Term, command: str) -> None:
        t.expect("[a]bort: ")
        t.send("s")
        t.expect("exit to come back")
        t.send(command)
        t.send("exit")

    # --- tests -------------------------------------------------------------

    def test_version_and_help(self) -> None:
        for flag in ("--version", "-v"):
            r = self.run_plain(flag)
            self.assertEqual((r.returncode, r.stdout), (0, "gh-update-stack dev\n"))
        r = self.run_plain("--help")
        self.assertEqual(r.returncode, 0)
        self.assertIn("gh pr update-branch", r.stdout)
        r = self.run_plain("--bogus")
        self.assertEqual(r.returncode, 1)
        self.assertIn("unknown flag: --bogus", r.stderr)

    def test_preview_lists_conflicts_including_chained_ones(self) -> None:
        t = self.term("2")
        t.expect("#1  PR one  1 behind master")
        t.expect("✗ f.txt")
        # #2 does not conflict with a today; it will once master is merged into a.
        t.expect("#2  PR two (draft)")
        t.expect("✗ h.txt")
        t.expect("Update 2 PRs, starting at #1? [y/N] ")
        t.send("n")
        t.expect("Aborted.")
        self.assertEqual(t.wait(), 1)
        self.assertEqual(self.refs(), self.start_refs)

    def test_stack_target(self) -> None:
        r = self.run_plain("https://github.com/acme/widgets/stack/7")
        self.assertIn("acme/widgets · stack #7", r.stdout)
        self.assertIn("#2  PR two", r.stdout)

    def test_without_terminal_stops_and_pushes_nothing(self) -> None:
        r = self.run_plain("2")
        self.assertEqual(r.returncode, 1)
        self.assertIn("no terminal to answer on, pass -y", r.stderr)
        r = self.run_plain("-y", "2")
        self.assertEqual(r.returncode, 1)
        self.assertIn("#1: GraphQL: merge conflict", r.stderr)
        self.assertEqual(self.refs(), self.start_refs)
        self.assert_cleaned_up()

    def test_resolve_in_shell_commits_default_message_and_pushes(self) -> None:
        t = self.term("2")
        t.send("y")
        t.expect("conflicts:")
        self.resolve_in_shell(t, "git checkout --theirs f.txt && git add f.txt")
        t.expect("[a]bort: ")
        t.send("c")
        t.expect("Push to a? [y/N] ")
        t.send("y")
        t.expect("#1       pushed, waiting … done")
        # #2 conflicts now; leave it.
        t.expect("[a]bort: ")
        t.send("a")
        t.expect("Aborted.")
        self.assertEqual(t.wait(), 1)

        a = self.refs()["a"]
        self.assertEqual(
            self.remote_git("log", "-1", "--format=%B", a),
            "Merge branch 'master' into a\n\n# Conflicts:\n#\tf.txt",
        )
        self.assertEqual(
            self.remote_git("log", "-1", "--format=%P", a).split(),
            [self.start_refs["a"], self.start_refs["master"]],
        )
        self.assertEqual(self.remote_git("show", f"{a}:f.txt"), "f-m")
        self.assertEqual(self.refs()["b"], self.start_refs["b"])
        self.assert_cleaned_up()

    def test_merge_shows_base_and_records_resolutions(self) -> None:
        """Without any git config: zdiff3 markers, rerere on, kept for the shell."""
        t = self.term("-y", "2")
        self.resolve_in_shell(
            t,
            "grep -q '^||||||| ' f.txt && git config rerere.enabled"
            " && echo merge-config-$((40+2))",
        )
        t.expect("merge-config-42")
        t.expect("[a]bort: ")
        t.send("a")
        self.assertEqual(t.wait(), 1)
        self.assert_cleaned_up()

    def test_continue_refused_while_files_unresolved(self) -> None:
        t = self.term("-y", "2")
        t.expect("[a]bort: ")
        t.send("c")
        t.expect("files left to resolve")
        t.expect("[a]bort: ")
        t.send("a")
        self.assertEqual(t.wait(), 1)
        self.assertEqual(self.refs(), self.start_refs)
        self.assert_cleaned_up()

    def test_whole_stack_with_yes(self) -> None:
        t = self.term("-y", "2")
        self.resolve_in_shell(t, "git checkout --theirs f.txt && git add f.txt")
        t.expect("[a]bort: ")
        t.send("c")
        t.expect("#1       pushed, waiting … done")
        self.resolve_in_shell(t, "git checkout --ours h.txt && git add h.txt")
        t.expect("[a]bort: ")
        t.send("c")
        t.expect("#2       pushed, waiting … done")
        t.expect("Done.")
        self.assertEqual(t.wait(), 0)
        self.assertNotIn("Push to", t.out)
        self.assertEqual(self.remote_git("rev-list", "--count", "b..a"), "0")
        self.assert_cleaned_up()

        t = self.term("-y", "2")
        t.expect("Nothing to update.")
        self.assertEqual(t.wait(), 0)

    def test_rejected_push_is_never_forced_and_keeps_the_merge(self) -> None:
        t = self.term("-y", "2")
        # Someone pushes to the PR branch while the user resolves.
        race = (
            "git push -q origin $(git commit-tree origin/a^{tree} -p origin/a -m other)"
            ":refs/heads/a && git checkout --theirs f.txt && git add f.txt"
        )
        self.resolve_in_shell(t, race)
        t.expect("[a]bort: ")
        t.send("c")
        t.expect("push to a rejected; the merge is kept in ")
        self.assertEqual(t.wait(), 1)
        a = self.refs()["a"]
        self.assertEqual(self.remote_git("log", "-1", "--format=%s", a), "other")
        kept = [p for p in self.scratch.iterdir()]
        self.assertEqual(len(kept), 1)
        self.git("worktree", "remove", "--force", str(kept[0] / "pr-1"))

    def test_signal_at_the_menu_cleans_up(self) -> None:
        t = self.term("-y", "2")
        t.expect("[a]bort: ")
        os.kill(t.pid, signal.SIGTERM)
        self.assertEqual(t.wait(), 130)
        self.assertEqual(self.refs(), self.start_refs)
        self.assert_cleaned_up()


if __name__ == "__main__":
    unittest.main()
