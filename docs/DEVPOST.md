# Devpost submission draft

Copy each section into the matching field on the Devpost form. Check every claim before submitting.

**Name:** Decorped

**Tagline:** Decode one corporate euphemism a day.

**Links:**

- Play: https://decorped.com/
- Code: https://github.com/adipro1/decorped

---

## Inspiration

When a company lays off hundreds of people, the announcement rarely says so. It says it is
"aligning our teams and resources with our top strategic priorities" or "changing how we organize
our leadership". We noticed how often teenagers read these lines about the apps, games and brands
they use without realising what they mean. We wanted a quick, fun way to practise reading through
them, and daily puzzle games showed us the format: one short puzzle a day, the same for everyone,
with a result you can share.

## What it does

Every day, Decorped shows one short sentence copied word for word from a real company announcement.

1. **What does it really mean?** Pick the plain-English meaning from four options (layoffs, an outage,
   a factory closing…). One try, and you see the right answer before moving on.
2. **Who said it?** Guess the company in up to six tries. You start with a clue from the original
   article, with the company's name blacked out. Each miss shows how your guess compares with the
   answer (industry, country, founded earlier or later, more or fewer staff) and reveals more of
   the article.
3. **The answer:** the full quote, the company, what it meant, and a link to the source. Then
   share a spoiler-free result with friends.

It also has an archive of past days, stats and streaks, and light and dark themes. It works on
phones and laptops: on a laptop the quote and clue sit next to the hint board, so a whole puzzle
fits on one screen without scrolling (a button switches back to one column).

## How we built it

- **The game:** Svelte 5 and TypeScript (strict), built with Vite and hosted as static files on
  GitHub Pages. No backend, no accounts, no cookies. Progress is stored on the player's device;
  the site only sends anonymous counts (visits, answers, results) to GoatCounter, which a stats
  dashboard on our test version reads back.
- **Game logic as pure functions:** picking the puzzle of the day, the game's state machine,
  company comparison, search and scoring live apart from the UI and are covered by Vitest tests.
  CI runs type checks, linting, tests and a content check on every pull request.
- **Content rules in code:** because the quotes come from real companies, a validator rejects any
  puzzle without an https source, with the company's name visible in a clue, with a duplicate
  quote or with broken answer options. Only puzzles a person has verified are published; new
  ones wait on a separate preview page until they are checked.
- **A puzzle pipeline:** a separate Python tool reads recent announcements from 141 brands
  teenagers know. It finds the sentence that talks around the bad news and drafts a puzzle: masked
  clues, answer options, explanation and company facts. A person then picks, checks and approves
  each puzzle.
- **Accessibility:** full keyboard play, a proper ARIA combobox for search, screen reader
  announcements for new clues and results, reduced-motion support and checked colour contrast.

## Challenges we ran into

- **Never putting words in a company's mouth.** Every quote has to be exact and sourced, so content
  was slower to make than invented examples. We encoded the rules in a validator and a checklist
  instead of trusting memory.
- **Fair puzzles.** Corporate language is vague on purpose, so some wrong answers could also be
  read as right. We playtested with friends and reworded answer options while checking each
  puzzle against its source, so only one option really fits.
- **Clues on small screens.** Each clue repeats the earlier text, so on phones the new part ended
  up below the fold. We now show only the new part on phones, with the rest one tap away.
- **Accurate company facts.** The hint tiles compare founding year, country and size, so one wrong
  fact makes a hint lie. We checked every company against Wikipedia.

## Accomplishments that we're proud of

- A complete, polished daily game that works well on a phone.
- Real quotes, each linked to its source, with rules enforced in code.
- A pipeline that turns real announcements into draft puzzles for a person to review.

## What we learned

- How to keep game rules testable by separating pure logic from the UI.
- How much wording matters: a single word in an answer option can make a puzzle feel unfair.
- How to build accessible custom controls (comboboxes, dialogs, live regions).

## What's next for Decorped

- More verified puzzles, so there's a new one every day.
- A "translation card" players can share: the corporate sentence next to what it really meant.
- Teacher mode: a week of puzzles for media-literacy lessons.

## Built with

svelte, typescript, vite, vitest, python, github-pages, github-actions

---

## Before submitting

- [ ] At least 7 puzzles verified, so https://decorped.com/ has today's puzzle (unverified ones
      stay on https://decorped.com/preview/ only).
- [ ] Screenshots: use `docs/screenshots/` (phones from 15 December, the laptop one from the
      side-by-side layout on 16 December).
- [ ] Demo video recorded (issue #22).
- [ ] Every claim above still true.
