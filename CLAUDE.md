# Decorped: instructions for Claude Code

## ⚠️ MOST IMPORTANT RULE: content

These are the content rules, copied word for word from the project brief. They override everything else in this file.

The quotes are real statements by real companies. A made-up or changed quote would put words in a real company's mouth, so:

- Do not write, invent, paraphrase or "approximate" any company quote yourself, not even as an example. Create exactly 3 placeholder puzzles whose quote text is literally "PLACEHOLDER: paste a real quote here", with `verified: false`, using fictional companies named "Example Corp A/B/C" in a separate `content/companies.example.json`.
- `companies.json` may contain real companies only with facts we fill in ourselves; create it with the 3 fictional example companies only.
- `scripts/validate-content.ts` must fail the build when:
  - in a production build: puzzle #1 is not released yet, or a puzzle marked verified still has a "PLACEHOLDER" quote. Unverified puzzles don't fail the production build: they are held back (see the release boundary below);
  - `sourceUrl` is missing or not https;
  - `companyId` doesn't exist in the company list;
  - the company's name or any alias appears in the quote or in any reveal step;
  - there aren't exactly 4 meaning options, or `correctMeaning` is out of range;
  - two puzzles share the same quote.
- Write `content/CONTENT_GUIDE.md` for whoever adds puzzles, covering:
  - which companies to pick (brands 13–18-year-olds know);
  - how to find announcements (official company newsrooms, investor relations pages, reputable news reports quoting them);
  - quotes must be copied word for word and kept short (one or two sentences), with the source linked;
  - never cut a quote in a way that changes its meaning;
  - avoid announcements about deaths, accidents, violence or other tragedies;
  - the three wrong meaning options must be plausible;
  - how to fill in company facts and where to check them;
  - a checklist to tick before setting `verified: true`.

**How this was set up, and what it means for you, Claude:**

- The 3 placeholder puzzles and `content/companies.example.json` were removed once the puzzle pipeline found real puzzles (December 2026). `content/companies.json` holds real companies only: the puzzles' answers, plus the watched brands that the pipeline's `companies` command adds so players have more to guess from.
- When a person asks you to add a puzzle, **they** must give you the exact quote text and the source URL. You may format it into JSON, but never type, complete, "clean up", translate or reconstruct quote text from memory. If any wording is missing or uncertain, stop and ask. Always set `verified: false`; only a human sets it to `true` after the checklist in `content/CONTENT_GUIDE.md`.
- Never put real company quotes in tests or code examples. Use the fictional fixtures in `tests/fixtures.ts`.
- Company facts (country, founded, employees) must come from a source the person checked, not from your memory.
- Adding pipeline suggestions as puzzles: follow `tools/puzzle-pipeline/docs/using.md` (step 3), including the `Drops:` line in the pull request description.

## The game

Decorped is a daily browser game. Each day players see one short, real sentence from a company announcement written in corporate euphemism. **Round 1, "What really happened?"**: pick the plain-English meaning from 4 options (one try). **Round 2, "Who said it?"**: guess the company from an autocomplete list, up to 6 guesses. After each wrong guess the player sees how it compares to the answer (industry match/miss, country match/miss, founded earlier/later, size bigger/smaller), and a little more of the original announcement is revealed. The **end screen** shows the full quote, the company, the date, a link to the source and a one-line "what it actually meant". The **share text** is spoiler-free:

```
Decorped #12
Meaning: ✅
Company: 🟥🟥🟩 3/6
```

Puzzle #1 is on 10 December 2026 (player's local date). Hackathon: Meltdown Hacks, 10–16 December 2026.

## Tech stack

Vite + TypeScript (strict) + **Svelte 5** (runes: `$state`, `$derived`, `$props`, `$effect`). No backend, no SvelteKit: Svelte compiles to plain JS and the site is static files on GitHub Pages. Vitest for tests, ESLint + Prettier. Node 22+ (see `.nvmrc`).

## Folder structure

```
src/shared/types.ts     THE CONTRACT: shared types, constants, function signatures
src/game/               engine (pure logic): puzzle number, puzzle choice, state machine,
                        comparison, search, reveal steps, scoring. index.ts = public API
src/ui/                 Svelte components: App (screens/phases), MeaningRound, CompanyRound,
                        Autocomplete, ComparisonRows, EndScreen, StatsDialog, HelpDialog, Modal…
                        format.ts (pure display helpers), motion.ts (transitions)
src/share/              share text, stats and streaks, localStorage
src/main.ts             entry point: mounts App.svelte
content/                puzzles.json, companies.json, CONTENT_GUIDE.md
scripts/                validate-content.ts (CLI) + content-rules.ts (the rules, tested)
tools/puzzle-pipeline/  Python: puzzle suggestions from company announcements (README + docs/, pytest)
tests/                  Vitest unit tests; fixtures.ts has fictional test data
.github/                CI, Pages deploy, Suggest puzzles / Drop suggestions workflows, PR template
```

There are **no fixed roles**: both people may work anywhere. The UI imports game logic only from `src/game/index.ts`.

## The contract: `src/shared/types.ts`

This file is the contract between the engine and the UI. **Never change it without putting `[contract]` in the pull request title** and ticking "I changed the contract" in the PR template, because it affects both people. Prefer adding over changing; never rename or remove a field without saying so.

## Workflow rules

- **Never commit to `main`.** `main` is protected: every change goes through a pull request with a green CI check.
- **Claim before you start.** Before starting a task, claim its GitHub issue: `gh issue edit <n> --add-assignee @me`. **Never start an issue someone else has claimed** (check with `gh issue view <n>`). If you're unsure what's free: `gh issue list --assignee "" --milestone "<day>"`.
- **One branch per task**, named `<name>/<task>` (e.g. `adi/autocomplete-keyboard`, `manuel/end-screen`), linked to its issue: put `Closes #<n>` in the PR description. Names: `adi`, `manuel`.
- **`content/puzzles.json` is edited by both of us**: add new puzzles **at the end of the list only**, and merge content pull requests quickly.
- **Small pull requests.** One task each; split anything big.
- **Run `npm run check` before every push.**
- **`git pull --rebase origin main` before starting work each day** (and before opening a PR).
- **Write or update a test for every logic change.**
- When resolving a conflict in `puzzles.json`, keep both sets of puzzles and renumber the later ones; `npm run validate` checks the numbering.

## Code style

- TypeScript strict; **no `any`** (lint error). Use `unknown` and narrow it.
- Game logic (`src/game/`) is **small pure functions**: state in, new state out, no DOM, no `localStorage`, no `Date.now()` inside logic (pass dates in).
- Each module starts with a one-line comment saying what it does.
- UI is Svelte 5 components in `src/ui/` (`<script lang="ts">`, runes mode; no Svelte 4 syntax like `export let` or `$:`). Each component starts with a one-line comment in its `<script>`.
- Components stay thin: game rules live in `src/game/` as pure functions with tests, and components call them. Use `$state.raw` for engine state (it is replaced, never mutated).
- Never use `{@html}` with quote or user text.
- **No new dependencies without asking** both people first.
- Prettier formats everything (`npm run format`); line endings are LF on every OS.

## Commands

```
npm ci                 install exactly what package-lock.json says (use this, not npm install)
npm run dev            dev server at http://localhost:5173/
npm run check          typecheck + lint + tests + content check (run before every push)
npm test               unit tests only
npm run test:watch     tests in watch mode
npm run validate       content check (development rules: unverified puzzles allowed)
npm run format         format all files with Prettier
npm run build          public build: only released puzzles (FAILS if puzzle #1 isn't verified)
npm run build:demo     build with every puzzle, the test banner and admin tools
npm run build:preview  the preview build for https://decorped.com/preview/ (into dist/preview)
npm run build:site     both: what the GitHub Pages deploy publishes
npm run preview        serve the last build locally
```

### Release boundary

The deploy publishes two builds of `main`:

- **https://decorped.com/** (public): only _released_ puzzles, the run from #1 up to the first puzzle that isn't verified. Later puzzles wait, so puzzle N stays the puzzle of day N. Unreleased puzzles are cut from `content/puzzles.json` before bundling (`releasedOnly` in `vite.config.ts`), so they never reach the public code. No test banner, no admin tools.
- **https://decorped.com/preview/** (preview): every puzzle, the test banner and admin tools, `noindex`. Not secret: anyone with the address can open it. It saves games under its own `decorped-preview:` keys, so testing never changes real stats.

The rule lives in `src/game/release.ts` (`releasedPuzzles`). The production content check prints what is released and warns when today's puzzle isn't released yet. `npm run build` fails if puzzle #1 isn't verified; until then `npm run build:site` (the deploy) puts the demo build at the root instead, with a warning on the run (`rootBuild` in `src/game/release.ts`, `scripts/build-site.ts`).
