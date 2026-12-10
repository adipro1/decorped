#!/usr/bin/env bash
# Moves the suggestion list (suggestions.json, proposed.txt) and the announcements earlier runs turned
# down (checked.json) between this checkout and the branch that stores them, puzzle-suggestions. Used by the "Suggest puzzles" and "Drop suggestions" workflows.
#   state.sh get            copy the files from the branch into tools/puzzle-pipeline/
#   state.sh put MESSAGE    commit the files to the branch (replacing its single commit) and push
# `get` fails when the branch exists but cannot be read, so `put` never overwrites the stored list
# with an empty one.
set -euo pipefail
branch="${STATE_BRANCH:-puzzle-suggestions}"
here="$(cd "$(dirname "$0")" && pwd)"
files=(suggestions.json proposed.txt checked.json)

case "${1:-}" in
  get)
    heads="$(git ls-remote --heads origin "$branch")"
    if [ -z "$heads" ]; then
      echo "No branch $branch yet: starting an empty suggestion list."
      exit 0
    fi
    git fetch --depth 1 origin "$branch"
    for f in "${files[@]}"; do
      if git cat-file -e "FETCH_HEAD:$f" 2>/dev/null; then
        git show "FETCH_HEAD:$f" > "$here/$f"
      else
        rm -f "$here/$f"
      fi
    done
    ;;
  put)
    dir="$(mktemp -d)"
    for f in "${files[@]}"; do
      if [ -f "$here/$f" ]; then
        cp "$here/$f" "$dir/"
      fi
    done
    cat > "$dir/README.md" <<'README'
# Puzzle suggestions

This branch stores the puzzle pipeline's suggestion list (`suggestions.json`), the source URLs
it has suggested (`proposed.txt`) and the announcements it checked and turned down
(`checked.json`), so later runs skip them. The "Suggest puzzles" and "Drop suggestions" workflows rewrite it;
do not edit it by hand. See `tools/puzzle-pipeline/README.md` on `main`.
README
    cd "$dir"
    git init -q -b "$branch"
    git config user.name "github-actions[bot]"
    git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
    git add -A
    git commit -q -m "${2:-Update the suggestion list}"
    git push -q --force "https://x-access-token:${GH_TOKEN}@github.com/${GITHUB_REPOSITORY}.git" "HEAD:$branch"
    ;;
  *)
    echo "usage: state.sh get | put MESSAGE" >&2
    exit 2
    ;;
esac
