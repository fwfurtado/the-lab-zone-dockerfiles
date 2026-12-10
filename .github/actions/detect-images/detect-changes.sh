#!/usr/bin/env bash
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
catalog=.github/images.json
mode=${1:-}
# Reject malformed/duplicate entries, unsafe paths and missing Dockerfiles.
jq -e 'type == "array" and length > 0 and
  all(.[]; type == "object" and
    (.name | type == "string" and test("^[a-z0-9][a-z0-9-]*$")) and
    (.no_cache_filters | type == "string") and
    (.security_scan | type == "boolean")) and
  ([.[].name] | length == (unique | length))' "$catalog" >/dev/null
while IFS= read -r name; do
  [[ -f "$name/Dockerfile" ]] || { echo "Missing Dockerfile: $name" >&2; exit 1; }
done < <(jq -r '.[].name' "$catalog")
case "$mode" in
  all) jq -c '.' "$catalog" ;;
  select)
    jq -ce --arg name "${2:?image required}" '[.[] | select(.name == $name)] | if length == 1 then . else error("Unknown image") end' "$catalog" ;;
  diff|pr)
    base=${2:?base required}
    head=${3:?head required}
    git rev-parse --verify "$head^{commit}" >/dev/null
    if [[ "$base" =~ ^0{40}$ ]]; then
      [[ "$mode" == diff ]] || exit 1
      jq -c '.' "$catalog"
      exit
    fi
    git rev-parse --verify "$base^{commit}" >/dev/null
    if [[ "$mode" == pr ]]; then
      base=$(git merge-base "$base" "$head")
    fi
    # NUL-delimited paths preserve unusual filenames; disable rename detection
    # so moving a file between image directories selects both.
    changed=$(git diff --no-renames --name-only -z "$base" "$head" | jq -Rsc 'split("\u0000") | map(select(length > 0))')
    # Shared CI changes validate every image on PRs, but do not publish
    # unrelated images on main (semver is scoped to each image).
    jq -c --argjson changed "$changed" --arg mode "$mode" '
      if $mode == "pr" and any($changed[]; startswith(".github/")) then .
      else [.[] | . as $image | select(any($changed[]; startswith($image.name + "/")))]
      end' "$catalog"
    ;;
  *) echo "Usage: $0 all | select NAME | diff BASE HEAD | pr BASE HEAD" >&2; exit 2 ;;
esac
