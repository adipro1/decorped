# Decorped

**Decode one corporate euphemism a day.**

Every day you get one short, real sentence from a company announcement, like the ones that say
"realigning" when they mean "firing people".

1. **What really happened?** Pick the plain-English meaning from 4 options. One try.
2. **Who said it?** Guess the company in up to 6 tries. After each miss you see how your guess
   compares (industry, country, founded earlier/later, bigger/smaller) and a bit more of the
   original announcement.
3. See the full quote, the source and what it actually meant, then share your spoiler-free result.

Built for [Meltdown Hacks](https://devpost.com/) (10–16 December 2026).

**Play:** https://adipro1.github.io/decorped/

---

## Getting started

You need about 15 minutes the first time. Commands go in **Terminal** (Mac) or **PowerShell** (Windows).

### 1. Install Node.js and the GitHub CLI

**Mac** (with [Homebrew](https://brew.sh); install that first if `brew --version` fails):

```bash
brew install node@22 gh git
```

**Windows** (winget is built into Windows 10 and 11):

```powershell
winget install OpenJS.NodeJS.LTS GitHub.cli Git.Git
```

Close and reopen the terminal, then check: `node --version` must say **v22 or newer**, and `gh --version` and `git --version` must work.
(Alternatively, download Node.js LTS from https://nodejs.org and the GitHub CLI from https://cli.github.com.)

### 2. Log in to GitHub

```bash
gh auth login
```

Choose **GitHub.com**, **HTTPS**, "Yes" to authenticate Git, and **Login with a web browser**.

Then tell git your name (once per computer):

```bash
git config --global user.name "Your Name"
```

### 3. Accept the invitation

Open the email from GitHub, or go to https://github.com/adipro1/decorped/invitations, and click
**Accept invitation**.

### 4. Download the project

```bash
gh repo clone adipro1/decorped
cd decorped
```

### 5. Install dependencies

```bash
npm ci
```

Always use `npm ci` (not `npm install`): it installs exactly the versions in `package-lock.json`, so
we have identical setups. Only run `npm install <package>` if we both agreed to add a dependency.

### 6. Run the game

```bash
npm run dev
```

Open http://localhost:5173/decorped/. Edits reload automatically. Press `Ctrl+C` to stop.

### 7. Start Claude Code

In the `decorped` folder:

```bash
claude
```

Claude reads `CLAUDE.md` automatically: it knows the rules, the folder structure and the workflow.

---

## Daily workflow

```bash
# 1. Start of the day: get the latest main
git checkout main
git pull --rebase origin main
npm ci                       # only needed if package-lock.json changed

# 2. Pick an unclaimed issue for today and claim it
gh issue list --assignee "" --milestone "10 Dec"
gh issue edit 12 --add-assignee @me

# 3. Make a branch: <your-name>/<task>
git checkout -b adi/autocomplete-keyboard

# 4. Work, commit often
git add -A
git commit -m "Add arrow-key navigation to autocomplete"

# 5. Before every push
npm run check

# 6. Push and open a pull request (write "Closes #12" in the description)
git push -u origin HEAD
gh pr create --fill

# 7. When CI is green, merge it and delete the branch
gh pr checks --watch
gh pr merge --squash --delete-branch
```

Rules (full list in [CLAUDE.md](CLAUDE.md)):

- Never commit to `main`; it's protected anyway.
- Never start an issue someone else has claimed.
- Small pull requests, one task each.
- New puzzles go **at the end** of `content/puzzles.json` only; merge content PRs quickly.
- Changing `src/shared/types.ts` needs `[contract]` in the PR title.
- **Quotes are copied word for word from a real source, never written or paraphrased.** See
  [content/CONTENT_GUIDE.md](content/CONTENT_GUIDE.md).

## Commands

| Command              | What it does                                                                   |
| -------------------- | ------------------------------------------------------------------------------ |
| `npm run dev`        | Dev server with hot reload                                                     |
| `npm run check`      | Typecheck, lint, tests and content check                                       |
| `npm test`           | Unit tests                                                                     |
| `npm run validate`   | Check `content/*.json` against the content rules                               |
| `npm run format`     | Format everything with Prettier                                                |
| `npm run build`      | Production build (fails while placeholder or unverified puzzles exist)         |
| `npm run build:demo` | Build that allows unverified puzzles and shows the test banner and admin tools |
| `npm run preview`    | Serve the last build                                                           |

The puzzle pipeline in [`tools/puzzle-pipeline`](tools/puzzle-pipeline/README.md) is a separate
Python tool. Run "Suggest puzzles" in the GitHub Actions tab to get a list of puzzle suggestions
taken from company announcements. Add the ones you pick to `content/puzzles.json` in a pull request,
with the pipeline's `add` command and any fixes, and list their ids on a `Drops: 3, 5` line of its
description: the "Drop suggestions" workflow checks the line and, after the merge, removes them from
the list. Its [usage guide](tools/puzzle-pipeline/docs/using.md) walks through every step; its [README](tools/puzzle-pipeline/README.md) links the rest of its
documentation.

### Admin tools

The dev server and the demo build (`npm run build:demo`, which the GitHub Pages site uses until the
puzzles are verified) show a test banner at the top. Its buttons:

- **Random puzzle** opens a random puzzle other than the one on screen, from the start.
- **Restart** forgets your game of the puzzle on screen and starts it again.
- **Admin** opens a panel that also goes to any puzzle (future ones included), skips round 1 with the
  right answer, shows the answer and its source, and deletes all saved stats and games.

A link such as `?puzzle=7` opens that puzzle too. Production builds (`npm run build`) have no
banner and no admin tools.

## Troubleshooting

- **`npm ci` fails with "engine" errors**: your Node is too old; install Node 22+.
- **Windows: "running scripts is disabled"** in PowerShell: run
  `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.
- **Prettier complains about every file on Windows**: run `git config --global core.autocrlf false`,
  then `git rm --cached -r . && git reset --hard` (only with no uncommitted work).
- **Merge conflict in `puzzles.json`**: keep both sets of puzzles, renumber the later ones, then
  `npm run validate`.
