class GhUpdateStack < Formula
  desc "Update every PR in a GitHub stack with its base branch"
  homepage "https://github.com/i-kucher/gh-update-stack"
  url "https://github.com/i-kucher/gh-update-stack/archive/refs/tags/v0.3.1.tar.gz"
  sha256 "4b0c139cea1d917e5b0916d5afdfbb3192c6169bc50b14f7f75ba13906d0c8c9"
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
