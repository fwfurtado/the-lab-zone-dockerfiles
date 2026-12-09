#!/usr/bin/env bash
set -euo pipefail
script="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/detect-changes.sh"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
git init -q
git config user.email test@example.invalid
git config user.name Test
mkdir -p .github alpha beta
printf '[{"name":"alpha","no_cache_filters":"","security_scan":false},{"name":"beta","no_cache_filters":"scan","security_scan":true}]\n' > .github/images.json
touch alpha/Dockerfile beta/Dockerfile
git add . && git commit -qm initial
base=$(git rev-parse HEAD)
expect() {
  local expected=$1; shift
  local actual
  actual=$(bash "$script" "$@" | jq -c '[.[].name]')
  [[ "$actual" == "$expected" ]] || { echo "FAIL: $* -> $actual expected $expected" >&2; exit 1; }
  echo "PASS: $*"
}
expect '["alpha","beta"]' all
expect '["beta"]' select beta
if bash "$script" select missing >/dev/null 2>&1; then exit 1; fi
echo "PASS: unknown image rejected"
expect '[]' diff "$base" "$base"
echo alpha > alpha/file
git add . && git commit -qm alpha
one=$(git rev-parse HEAD)
expect '["alpha"]' diff "$base" "$one"
echo beta > 'beta/file with space'
git add . && git commit -qm beta
two=$(git rev-parse HEAD)
expect '["alpha","beta"]' diff "$base" "$two"
expect '["beta"]' diff "$one" "$two"
expect '["alpha","beta"]' diff 0000000000000000000000000000000000000000 "$two"
echo shared > .github/shared
git add . && git commit -qm shared
shared=$(git rev-parse HEAD)
expect '[]' diff "$two" "$shared"
expect '["alpha","beta"]' pr "$two" "$shared"
# Divergent base: PR comparison must not include base-only changes.
git checkout -q --detach "$base"
echo base-only > beta/base
git add . && git commit -qm base-only
divergent=$(git rev-parse HEAD)
expect '["alpha"]' pr "$divergent" "$one"
# Rename across directories must select both.
git checkout -q --detach "$two"
git mv alpha/file beta/moved
git commit -qm move
expect '["alpha","beta"]' diff "$two" HEAD
echo readme > README.md
git add . && git commit -qm docs
expect '[]' diff HEAD~1 HEAD
rm beta/Dockerfile
if bash "$script" all >/dev/null 2>&1; then exit 1; fi
echo "PASS: missing Dockerfile rejected"
