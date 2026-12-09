class GhUpdateStack < Formula
  desc "Update every PR in a GitHub stack with its base branch"
  homepage "https://github.com/i-kucher/gh-update-stack"
  url "https://github.com/i-kucher/gh-update-stack.git",
      using:    :git,
      tag:      "v0.2.0",
      revision: "9fb4c6227291246ef41da16d792bf5662e743af9"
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
