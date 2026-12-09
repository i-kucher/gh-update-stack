class GhUpdateStack < Formula
  desc "Update every PR in a GitHub stack with its base branch"
  homepage "https://github.com/i-kucher/gh-update-stack"
  url "https://github.com/i-kucher/gh-update-stack/archive/refs/tags/v0.3.0.tar.gz"
  sha256 "c2feb697b9e3e06da09432c93c593dc1f4b6d48c2064a4e8da1388605b0dad15"
  head "https://github.com/i-kucher/gh-update-stack.git", branch: "main"

  depends_on "bash"
  depends_on "gh"

  def install
    inreplace "gh-update-stack", %r{\A#!/usr/bin/env bash}, "#!#{formula_opt_bin("bash")}/bash"
    inreplace "gh-update-stack", /^VERSION=dev$/, "VERSION=#{version}"
    bin.install "gh-update-stack"
  end

  test do
    assert_match "update-branch", shell_output("#{bin}/gh-update-stack --help")
    assert_equal "gh-update-stack #{version}\n", shell_output("#{bin}/gh-update-stack --version")
  end
end
