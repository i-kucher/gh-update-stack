class GhUpdateStack < Formula
  desc "Update every PR in a GitHub stack with its base branch"
  homepage "https://github.com/i-kucher/gh-update-stack"
  url "https://github.com/i-kucher/gh-update-stack/archive/refs/tags/v0.2.2.tar.gz"
  sha256 "9c95ff9dd5d15a0e1e4773b80cd169bb3e9ba1166ea566d428a6e328be96bf8e"
  head "https://github.com/i-kucher/gh-update-stack.git", branch: "main"

  depends_on "bash"
  depends_on "gh"

  def install
    inreplace "gh-update-stack", %r{\A#!/usr/bin/env bash}, "#!#{formula_opt_bin("bash")}/bash"
    bin.install "gh-update-stack"
  end

  test do
    assert_match "update-branch", shell_output("#{bin}/gh-update-stack --help")
  end
end
