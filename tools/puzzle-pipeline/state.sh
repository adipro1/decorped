#!/usr/bin/env bash
# Moves the suggestion list (suggestions.json, proposed.txt) between this checkout and the branch
# that stores it, puzzle-suggestions. Used by the "Suggest puzzles" and "Add puzzles" workflows.
#   state.sh get            copy the files from the branch into tools/puzzle-pipeline/
#   state.sh put MESSAGE    commit the files to the branch (replacing its single commit) and push
set -euo pipefail
branch="${STATE_BRANCH:-puzzle-suggestions}"
here="$(cd "$(dirname "$0")" && pwd)"
files=(suggestions.json proposed.txt)

case "${1:-}" in
  get)
    if git fetch --depth 1 origin "$branch" 2>/dev/null; then
      for f in "${files[@]}"; do
        git show "origin/$branch:$f" > "$here/$f" 2>/dev/null || rm -f "$here/$f"
      done
    else
      echo "No branch $branch yet: starting an empty suggestion list."
    fi
    ;;
  put)
    dir="$(mktemp -d)"
    for f in "${files[@]}"; do
      [ -f "$here/$f" ] && cp "$here/$f" "$dir/"
    done
    cat > "$dir/README.md" <<'README'
# Puzzle suggestions

This branch stores the puzzle pipeline's suggestion list (`suggestions.json`) and the source URLs
it has suggested (`proposed.txt`). The "Suggest puzzles" and "Add puzzles" workflows rewrite it;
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
