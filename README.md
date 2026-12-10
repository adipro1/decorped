# Puzzle suggestions

This branch stores the puzzle pipeline's suggestion list (`suggestions.json`), the source URLs
it has suggested (`proposed.txt`) and the announcements it checked and turned down
(`checked.json`), so later runs skip them. The "Suggest puzzles" and "Drop suggestions" workflows rewrite it;
do not edit it by hand. See `tools/puzzle-pipeline/README.md` on `main`.
