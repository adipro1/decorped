# Content guide

How to add a puzzle to Decorped. Read this before you touch `puzzles.json` or `companies.json`.

> **The golden rule:** every quote is a real statement by a real company, copied **word for word**
> from a source we link to. Never write, invent, paraphrase, "fix" or approximate a quote, not even
> as an example or a test. Changing a quote puts words in a real company's mouth.

## 1. Pick a company

- Choose brands that **13–18-year-olds know and use**: games, social media, streaming, phones,
  fast food, drinks, fashion, sports brands, car makers, music, airlines.
- Prefer a **mix of industries and countries**, so the comparison hints in round 2 are useful.
- Avoid tiny or local companies that nobody could guess.

## 2. Find the announcement

Good sources, best first:

1. The company's **official newsroom** or press-release page (e.g. `news.<company>.com`, `/press`).
2. The company's **investor relations** page: shareholder letters, earnings releases, 8-K filings.
3. The company's **official blog or verified social account**.
4. **Reputable news outlets quoting the statement directly** (Reuters, AP, BBC, The Verge, Bloomberg,
   the Financial Times, and similar). Only use the words inside the quotation marks.

Good search terms: `"realign" layoffs press release`, `"difficult decision" site:<newsroom>`,
`"evolving our pricing"`, `"sunsetting"`, `"unauthorized access" statement`.

Do **not** use: forums, Reddit, unsourced blogs, AI chat answers, satire sites, or a news article's
own summary (words outside the quotation marks are not the company's words).

## 3. Copy the quote

- Copy it **word for word**: same words, same order, same spelling (British or American as in the
  source). Keep the original punctuation.
- Keep it **short: one or two sentences**, the most euphemistic ones.
- You may start or end the quote at a sentence boundary. **Never cut a quote in a way that changes
  its meaning**: do not drop a "not", a condition, a number or a qualifier, and do not glue together
  sentences that were far apart.
- If the quote itself names the company or product, pick a different sentence (the validator rejects
  quotes that contain the company name or an alias).

## 4. Avoid tragedies

Do not use announcements about **deaths, accidents, injuries, violence, disasters, suicides, abuse,
or other tragedies**, even when the wording is euphemistic. The game is meant to be funny about
corporate language, not about people being hurt. Layoffs, price rises, cancelled products, data
breaches, delays, CEO departures, store closures and the like are fine.

## 5. Write the reveal steps

`revealSteps` are **progressively longer exact excerpts** of the same announcement. One more is shown
after each wrong company guess. Write 4–5 steps, each giving a bit more context.

- Copy text exactly, but **replace the company's name with `[COMPANY]` and product names with
  `[PRODUCT]`**. These are the only changes allowed.
- Don't give the company away too early: the first steps should be the vaguest.

## 6. Write the meaning options

- `meaningOptions`: exactly **4** short, plain-English options (2–5 words each), e.g. "Layoffs",
  "Price increase", "Product cancelled", "Data breach", "Launch delayed", "CEO leaving",
  "Stores closing", "Service shutting down".
- The **three wrong options must be plausible**: someone who reads the quote carelessly could pick
  them. If one option is obviously silly, replace it.
- `correctMeaning`: the index (0–3) of the right option. Vary the position between puzzles.
- `meaningExplained`: **one plain sentence** of what actually happened, ideally with a number
  (e.g. "The company cut about 1,200 jobs, roughly 10% of its staff.") and backed by the source.

## 7. Add the company (if it's new)

Add it to `content/companies.json`. Check each fact in at least one of: the company's own "About" or
investor relations page, its latest annual report, or its Wikipedia infobox (then confirm the number
in the cited source).

`companies.json` also holds companies that are no puzzle's answer, so players have more to guess
from. The pipeline's `companies` command adds them from `brands.toml`, with facts from Wikidata and
Wikipedia; check those facts the same way before the site goes live.

| Field           | How to fill it in                                                                                                                                                                      |
| --------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `id`            | Lowercase slug, e.g. `"epic-games"`. Never change it once a puzzle uses it.                                                                                                            |
| `name`          | The name players know, e.g. `"Facebook"` or `"Meta"`. Pick one.                                                                                                                        |
| `aliases`       | Other names players might type: old names, parent names, short forms (`["Meta", "FB"]`).                                                                                               |
| `industry`      | One of the 12 in `src/shared/types.ts` (`tech`, `social-media`, `gaming`, `entertainment`, `retail`, `food-drink`, `fashion`, `automotive`, `telecom`, `finance`, `travel`, `health`). |
| `country`       | Two-letter ISO code of the headquarters: `US`, `GB`, `JP`, `DE`, `FR`, `KR`, `CN`, `SE`, …                                                                                             |
| `founded`       | Year the company (or its original predecessor brand) was founded.                                                                                                                      |
| `employeesBand` | 1 = under 1,000 · 2 = 1,000–9,999 · 3 = 10,000–49,999 · 4 = 50,000–99,999 · 5 = 100,000–500,000 · 6 = over 500,000. Use the most recent annual figure.                                 |

## 8. Add the puzzle

Add it **at the end** of `content/puzzles.json` (never in the middle: both of us edit this file).
`number` is the previous number + 1. Then run:

```
npm run validate
```

and fix anything it reports. Open a pull request labelled `content` and merge it quickly.

## Automated suggestions

The [puzzle pipeline](../tools/puzzle-pipeline/README.md) suggests puzzles. It copies quotes and
reveal steps word for word from SEC filings, official newsroom feeds and quoted statements in news
articles, and it fills in the meaning options, `meaningExplained` and company facts automatically.
Run "Suggest puzzles" in the GitHub Actions tab to get a list of suggestions. Add the ones you pick
in a pull request: the pipeline's `add` command appends them to the end of `puzzles.json`, and a
`Drops: 3, 5` line in the description removes them from the list once the pull request is merged
(see the [usage guide](../tools/puzzle-pipeline/docs/using.md#step-3-add-them-in-a-pull-request)).

Review each added puzzle with the checklist below, like a puzzle a person added. The automatic parts
need the closest look:

- **Reveal steps**: the masking catches the company's names and known products, but it can miss a
  product, a person (a CEO's name gives the company away) or a place.
- **Meaning options**: a classifier picks them, and skips announcements whose meaning it is unsure
  of. When the headline or text states the news plainly, the answer is one of the meanings it states;
  the suggestion list shows them and the classifier's confidence. Check that the source supports the
  answer.
- **Reveal steps from a news article**: they are the reporter's sentences around the quote, not the
  company's announcement. The suggestion carries a warning; replace them with excerpts of the
  company's own statement where you can find it.
- **Company facts**: they come from Wikidata or Wikipedia, which can be years out of date. The
  suggestion list names the source and the year of the employee count.

You can also turn an announcement you found yourself into a suggestion:
`python -m puzzle_pipeline from-url <url> --brand <name>`. The pipeline's
[usage guide](../tools/puzzle-pipeline/docs/using.md) walks through both workflows step by step.

## Checklist before setting `verified: true`

A **different person** from the one who added the puzzle should do this check if possible.

- [ ] I opened `sourceUrl` and it loads (https, not paywalled for most people, or archived).
- [ ] The source is an official company page or a reputable outlet quoting the company directly.
- [ ] `quote` matches the source **character for character** (I compared it side by side).
- [ ] The quote is one or two sentences and the cut does not change its meaning.
- [ ] Every reveal step is an exact excerpt, changed only by `[COMPANY]` / `[PRODUCT]`.
- [ ] Neither the quote nor the reveal steps give away the company name.
- [ ] `date` is the date of the announcement (YYYY-MM-DD) and matches the source.
- [ ] `companyId` is the company that made the statement.
- [ ] `meaningExplained` is true and supported by the source.
- [ ] The correct meaning is right and the 3 wrong ones are plausible but clearly wrong.
- [ ] The announcement is not about deaths, accidents, violence or other tragedies.
- [ ] The company's facts were checked in an official or cited source.
- [ ] `npm run validate` passes.
