class GhUpdateStackAT010 < Formula
  desc "Update every PR in a GitHub stack with its base branch"
  homepage "https://github.com/i-kucher/gh-update-stack"
  url "https://github.com/i-kucher/gh-update-stack/archive/refs/tags/v0.1.0.tar.gz"
  sha256 "e60f2197b5f6166006667b3871e0f21078675bafd61599fc2fd0fd28345b2ae2"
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
