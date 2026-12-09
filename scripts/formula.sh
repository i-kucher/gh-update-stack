#!/usr/bin/env bash
# formula.sh <version>: write Formula/gh-update-stack@<version>.rb for the
# release tarball of v<version>, and Formula/gh-update-stack.rb too when
# <version> is the newest one.
set -euo pipefail

version=${1:?usage: formula.sh <version>}
repo=i-kucher/gh-update-stack
url="https://github.com/$repo/archive/refs/tags/v$version.tar.gz"
cd "$(dirname "$0")/.."

sha=$(curl -fsSL "$url" | { sha256sum 2>/dev/null || shasum -a 256; } | cut -d' ' -f1)
[[ $sha =~ ^[0-9a-f]{64}$ ]] || { echo "cannot download $url" >&2; exit 1; }

# formula <class> <extra lines>
formula() {
  cat <<RUBY
class $1 < Formula
  desc "Update every PR in a GitHub stack with its base branch"
  homepage "https://github.com/$repo"
  url "$url"
  sha256 "$sha"
$2

  depends_on "bash"
  depends_on "gh"

  def install
    inreplace "gh-update-stack", %r{\A#!/usr/bin/env bash}, "#!#{formula_opt_bin("bash")}/bash"
$set_version    bin.install "gh-update-stack"
  end

  test do
    assert_match "update-branch", shell_output("#{bin}/gh-update-stack --help")
$test_version  end
end
RUBY
}

# The script has a VERSION line from 0.3.0 on.
set_version="" test_version=""
if [[ $(printf '%s\n' 0.3.0 "$version" | sort -V | head -1) == 0.3.0 ]]; then
  set_version='    inreplace "gh-update-stack", /^VERSION=dev$/, "VERSION=#{version}"'$'\n'
  test_version='    assert_equal "gh-update-stack #{version}\n", shell_output("#{bin}/gh-update-stack --version")'$'\n'
fi

mkdir -p Formula
formula "GhUpdateStackAT${version//./}" \
  '  keg_only :versioned_formula' \
  >"Formula/gh-update-stack@$version.rb"
echo "wrote Formula/gh-update-stack@$version.rb"

current=$(sed -nE 's#.*/v([0-9.]+)\.tar\.gz".*#\1#p' Formula/gh-update-stack.rb 2>/dev/null || true)
newest=$(printf '%s\n' "$version" "$current" | sed '/^$/d' | sort -V | tail -1)
if [[ $newest == "$version" ]]; then
  formula GhUpdateStack \
    "  head \"https://github.com/$repo.git\", branch: \"main\"" \
    >Formula/gh-update-stack.rb
  echo "wrote Formula/gh-update-stack.rb"
fi
