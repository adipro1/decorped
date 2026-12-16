# Decorped

**Decode one corporate euphemism a day.**

Companies rarely say "we fired 400 people". They say they are _"changing how we organize our
leadership and simplifying how we work across the company."_ Decorped is a daily browser game that
teaches you to read through that language, one real sentence at a time.

**▶ Play it: https://decorped.com/**. It runs in any browser, on phones and laptops, with
nothing to install and no sign-up.

<p align="center">
  <img src="docs/screenshots/phone-meaning.png" width="250" alt="Round 1: a real company quote with four possible meanings" />
  <img src="docs/screenshots/phone-company.png" width="250" alt="Round 2: a clue from the original article and hint tiles for each guess" />
  <img src="docs/screenshots/phone-end.png" width="250" alt="End screen: the company, what it meant, the source and the result" />
</p>

## Why

Teenagers read company news every day: layoffs at the apps they use, price rises, outages, data
breaches. The announcements are written so the bad news is easy to miss. Decorped turns spotting it
into a two-minute daily habit, the way Wordle did for words. Every quote is real and links to its
source, so players learn how corporate language really sounds.

## How to play

1. **Read the quote.** One short sentence, copied word for word from a real company announcement.
2. **What does it really mean?** Pick the plain-English meaning from four options. One try. You see the
   right answer before you move on.
3. **Who said it?** Guess the company in up to six tries. You start with a clue from the original
   article, with the company's name blacked out. Each miss shows how your guess compares to the
   answer (industry, country, founded earlier or later, more or fewer staff) and reveals a longer
   piece of the article.
4. **See the answer**: the full quote, the company, what it meant in plain words and a link to
   the source. Then share a spoiler-free result:

```
Decorped #4
Meaning: ✅
Company: 🟥🟥🟩 3/6
https://decorped.com/
```

A new puzzle unlocks at midnight. Missed days can be played from the archive, and stats and
streaks are kept on your device.

<p align="center">
  <img src="docs/screenshots/laptop-dark.png" width="760" alt="The game on a laptop in dark mode: the quote and clue next to the hint board" />
</p>

## Real quotes, checked by people

Putting words in a real company's mouth would be wrong, so the content has strict rules:

- **Quotes are never written or changed by us.** Each one is copied word for word from an official
  newsroom, an SEC filing or a reputable news report quoting the company, with the link saved
  alongside it. The rules are in [content/CONTENT_GUIDE.md](content/CONTENT_GUIDE.md).
- **A content check runs on every pull request** ([`scripts/content-rules.ts`](scripts/content-rules.ts)).
  It rejects a puzzle without an https source, a company name hidden in the clues, duplicate quotes
  or broken answer options. Only puzzles a person has marked as verified reach the public site; new
  ones wait on a separate preview page until they are checked.
- **A puzzle pipeline finds candidates.** [`tools/puzzle-pipeline`](tools/puzzle-pipeline/README.md)
  is a Python tool that reads recent announcements from 141 brands teenagers know. It finds
  the sentence that talks around the bad news and drafts the puzzle: masked clues, answer options,
  explanation and company facts. A person still picks, checks and approves every puzzle.
- **Company facts are checked against Wikipedia.** The hint tiles compare country, founding year and
  size, so each company's values are checked against its Wikipedia page.

## Built with

- **Svelte 5** (runes) and **TypeScript** in strict mode, built with **Vite**. The game is static
  files on GitHub Pages: no backend, no accounts, no cookies. Progress lives in `localStorage`.
  The public site sends anonymous counts (visits, round 1 answers, finished games, shares) to
  [GoatCounter](https://www.goatcounter.com/), nothing about the player; the preview's
  "Player stats" dashboard reads them back ([`src/share/analytics.ts`](src/share/analytics.ts)).
- **The game rules are pure functions** in [`src/game/`](src/game) (puzzle of the day, the state
  machine, comparisons, search, scoring), kept apart from the UI and covered by **Vitest** tests.
  CI runs type checks, linting, tests and the content check on every pull request.
- **Accessible**: full keyboard play, an ARIA combobox for company search, screen reader
  announcements for new clues and results, reduced-motion support, and colour contrast checked in
  light and dark mode.
- **Designed for phones first**, with light and dark themes and a share sheet on mobile.

## Run it locally

You need Node.js 22 or newer.

```bash
npm ci
npm run dev
```

Then open http://localhost:5173/. `npm run check` runs everything CI runs. The full team
guide (setup, workflow, commands, test tools) is in [CONTRIBUTING.md](CONTRIBUTING.md).

## Team

Made by Aditya Patel and Manuel Stieger for **Meltdown Hacks**, 10–16 December 2026.
Released under the [MIT License](LICENSE).
