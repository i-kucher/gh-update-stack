class GhUpdateStackAT021 < Formula
  desc "Update every PR in a GitHub stack with its base branch"
  homepage "https://github.com/i-kucher/gh-update-stack"
  url "https://github.com/i-kucher/gh-update-stack/archive/refs/tags/v0.2.1.tar.gz"
  sha256 "fa17da43dade30fcde42f6e0370e8ee9c2e92cb88f53b6e5ed9189b780c01ee3"
  keg_only :versioned_formula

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
