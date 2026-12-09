class GhUpdateStackAT020 < Formula
  desc "Update every PR in a GitHub stack with its base branch"
  homepage "https://github.com/i-kucher/gh-update-stack"
  url "https://github.com/i-kucher/gh-update-stack/archive/refs/tags/v0.2.0.tar.gz"
  sha256 "abe86521a7eb9f070a9d3f031a392de612895212f8240f6f7bc3e3d73ce7fa7e"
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
