class GhUpdateStack < Formula
  desc "Update every PR in a GitHub stack with its base branch"
  homepage "https://github.com/i-kucher/gh-update-stack"
  url "https://github.com/i-kucher/gh-update-stack.git",
      using:    :git,
      tag:      "v0.2.1",
      revision: "3b53e3dc460d6f2f00c9c85f728e3e08a8683334"
  head "https://github.com/i-kucher/gh-update-stack.git", branch: "main"

  depends_on "bash"
  depends_on "gh"

  def install
    inreplace "gh-update-stack", %r{\A#!/usr/bin/env bash}, "#!#{Formula["bash"].opt_bin}/bash"
    bin.install "gh-update-stack"
  end

  test do
    assert_match "update-branch", shell_output("#{bin}/gh-update-stack --help")
  end
end
