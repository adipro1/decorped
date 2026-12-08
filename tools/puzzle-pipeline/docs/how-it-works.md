# How the puzzle pipeline works

This page describes what the pipeline does with an announcement, step by step, and where each step
lives in the code. All modules are in `tools/puzzle-pipeline/puzzle_pipeline/`.

```mermaid
flowchart LR
    A[SEC filings<br/>newsroom feeds<br/>news articles] --> B[Fetch<br/>sources/]
    B --> C[Pick the quote<br/>euphemism.py]
    C --> D[Filter and classify<br/>classify.py]
    D --> E[Reveal steps<br/>mask.py]
    E --> F[Explanation<br/>explain.py]
    F --> G[Company facts<br/>wikidata.py]
    G --> H[(Suggestion list<br/>suggestions.py)]
    H -- "add IDS" --> I[content/puzzles.json]
```

`build.py` runs steps 2–6 for one announcement (`Builder.build`) and raises `Skip` with a reason when
the announcement cannot become a puzzle. `cli.py` runs the whole pipeline and manages the suggestion
list.

## 1. Fetch

The pipeline reads announcements of the brands listed in [`brands.toml`](../brands.toml): about 45
companies teenagers know, each with a game industry, an optional US stock ticker, aliases, product
names and newsroom feeds. `suggest --days N` reads announcements from today and the N days before.

| Source                | Module             | What it reads                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| --------------------- | ------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `edgar`: SEC EDGAR    | `sources/edgar.py` | Press releases attached as "exhibit 99" to Form 8-K and 6-K filings. The SEC's ticker list maps each brand's ticker to its SEC company number (CIK); EDGAR full-text search then finds those companies' filings that contain a phrase from `edgar_phrases` in `brands.toml`, such as "workforce reduction". The 8-K form itself is legal boilerplate, so only the exhibits are read. Needs `PIPELINE_USER_AGENT` ([setup](setup.md#1-a-contact-for-the-sec)). |
| `rss`: newsroom feeds | `sources/rss.py`   | Every post in the RSS/Atom feeds listed under `feeds` for a brand, such as a company's official newsroom.                                                                                                                                                                                                                                                                                                                                                     |
| `news`: news articles | `sources/news.py`  | Articles from the outlets in `news_domains` (Reuters, AP, BBC, The Verge, …) that mention a brand, found through the [GDELT](https://www.gdeltproject.org/) news search. Only text inside quotation marks counts, and only when its paragraph attributes it to the company: a spokesperson, a statement, a memo, the CEO, or the company's name with "said". Paragraphs that mention an analyst, a union, customers or another outside speaker are skipped.   |

`documents.py` turns each web page into paragraphs with [trafilatura](https://trafilatura.readthedocs.io/),
which drops menus, tables and footers, and collapses line breaks into single spaces. It changes no
words. spaCy (`en_core_web_sm`) splits the paragraphs into sentences; a sentence never spans two
paragraphs.

`http.py` names the pipeline in the User-Agent header of every request. Requests to the SEC carry
the contact from `PIPELINE_USER_AGENT`; requests to every other site carry only "Decorped puzzle
pipeline" and the repository URL, so the email address goes to the SEC alone. It retries failed requests up to
four times, and paces requests per site: at most five per second to the SEC and one every 5.5 seconds
to GDELT, which allows no more.

## 2. Pick the quote

`euphemism.py` scores each sentence with a weighted phrase list (`LEXICON`). Softening phrases raise
the score: "right-size" and "difficult decision" add 4, "streamline" and "realign" add 3,
"efficiencies" adds 2, and so on. The score is 0 for a sentence that:

- has fewer than 8 or more than 45 words;
- uses blunt words that state the bad news (`BLUNT`: "layoffs", "fired", "job cuts", "price
  increase", "hackers", "closing stores");
- contains legal or formatting boilerplate (`BOILERPLATE`: "forward-looking statements", "pursuant
  to", "Exhibit", links, email addresses);
- starts with a lowercase letter or ends with a colon (a cut-off fragment).

Each digit lowers the score by 0.15, because numbers make a sentence concrete, the opposite of a
euphemism.

The quote is the best-scoring sentence with a score of at least 4. When the next sentence also
scores at least 2 and both together stay within 60 words, the quote is both sentences. A sentence
that names the company or one of its products, or that contains any person or organisation name
spaCy recognises, never becomes a quote: the quote is shown to players before they guess the
company, and it cannot be masked.

When a cut leaves a quotation mark unmatched at the start or end of the quote (the closing mark of a
statement often falls in a later sentence), `trim_quote_marks` removes that one mark. Every other
character stays exactly as in the source.

## 3. Filter and classify

`classify.py` uses a zero-shot classifier,
[`MoritzLaurer/deberta-v3-large-zeroshot-v2.0`](https://huggingface.co/MoritzLaurer/deberta-v3-large-zeroshot-v2.0),
which rates how well the text supports each statement of the form "This announcement means that …".
It reads the quote with up to three sentences of context on each side.

**Tragedy filter.** The pipeline skips the announcement when any of its text contains a word such as
"died", "killed", "injured", "crash", "shooting" or "earthquake" (`TRAGEDY_WORDS`), or when the
classifier rates "someone died", "an accident or injury", "violence or a shooting" or "a natural
disaster" at 0.6 or more.

**Meaning.** The classifier then scores the 12 meanings below, plus "nothing bad is happening; it is
good news or a normal update". When that last statement wins, the announcement is skipped as good
news.

| Option shown to players | Statement the classifier tests                            |
| ----------------------- | --------------------------------------------------------- |
| Layoffs                 | the company is firing employees or cutting jobs           |
| Price increase          | prices are going up for customers                         |
| Product cancelled       | a product is being cancelled or discontinued              |
| Service shutting down   | an app, game or online service is shutting down           |
| Data breach             | hackers got access to customer data                       |
| Launch delayed          | a product launch is being delayed                         |
| CEO leaving             | a boss or top executive is leaving the company            |
| Closing locations       | stores, factories, offices or other locations are closing |
| Profits falling         | the company is making less money than expected            |
| Feature removed         | a feature is being removed from a product                 |
| Company being sold      | the company or part of it is being sold                   |
| Smaller for same price  | products are getting smaller or worse for the same price  |

The top meaning becomes the answer. The next three, which the model nearly chose, become the wrong
options, so they are plausible by construction. A hash of the source URL and the quote places the
answer at position 0, 1, 2 or 3, so the position varies between puzzles but stays the same when the
same announcement is built again. A suggestion whose answer scored below 0.3 carries the warning
"low classifier confidence".

## 4. Reveal steps

`build.py` builds up to five reveal steps. Each step is the quote plus one more neighbouring sentence
than the step before, alternately the sentence after and the sentence before. A step longer than 110
words ends the list; fewer than three steps skips the announcement as too short.

`mask.py` then replaces, in every step:

- the company's name and aliases with `[COMPANY]`, in any letter case and with any punctuation
  between their words ("Coca-Cola", "COCA COLA"), the way `scripts/content-rules.ts` checks them;
- the stock ticker after an exchange name, as in "(NASDAQ: [COMPANY])";
- product names with `[PRODUCT]`, only in their exact letter case, because many are ordinary words
  ("Switch", "Max"). The names come from `products` in `brands.toml` and from the company's
  subsidiaries, owned brands and products on Wikidata;
- names spaCy recognises: an organisation whose words all belong to the company's name becomes
  `[COMPANY]`; a product or a title of a work (games and shows are often tagged that way) becomes
  `[PRODUCT]`.

Person and place names stay, because the content guide allows only `[COMPANY]` and `[PRODUCT]` as
changes. A reviewer has to check that they do not give the company away.

## 5. Explanation

`explain.py` writes `meaningExplained` from a template per meaning. For layoffs, closed locations,
price increases and data breaches it looks for numbers within eight sentences on either side of the quote, such
as "approximately 1,200 employees" or "10% of our workforce", and uses them: "The company cut about
1,200 jobs, roughly 10% of its staff." Without a number it uses the plain template, for example "The
company cut jobs."

## 6. Company facts

For a company not yet in `content/companies.json`, `wikidata.py` builds the company entry:

- **Wikidata item**: `wikidata` in `brands.toml` when given; otherwise the item listed on a stock
  exchange with the brand's ticker; otherwise the first search result whose description sounds like
  a company.
- **country**: the country of the headquarters (property P159), or else the item's country (P17), as
  a two-letter code.
- **founded**: the earliest inception year (P571).
- **employeesBand**: from the most recent employee count (P1128), using the bands of
  `src/shared/types.ts`: 1 under 1,000; 2 up to 9,999; 3 up to 49,999; 4 up to 99,999; 5 up to
  500,000; 6 above. When Wikidata has no count, the pipeline reads the `num_employees` field of the
  company's English Wikipedia infobox.

`country`, `founded` and `employeesBand` in `brands.toml` override these. When a fact is still
missing, the announcement is skipped with "Wikidata has no …". The `industry` always comes from
`brands.toml`, because it is a game category, not a fact. The suggestion records the Wikidata link,
the employee count, its year and its source, so a reviewer can judge how current it is.

## 7. Choose and save

From one `suggest` run, the pipeline keeps the best results, at most `--max-new`: results without
warnings first, then the most euphemistic, then the most confident. It skips results whose source or
quote is already in `puzzles.json` or in the suggestion list, so two feeds carrying the same
statement give one suggestion. Results beyond the limit are not recorded, so a later run can still
offer them.

Before a suggestion is saved, and again before `add` writes a puzzle, `content.py` runs the checks of
`scripts/content-rules.ts` that the pipeline could fail: four different options, an answer in range,
an `https` source, at least one reveal step, and no company name or alias in the quote or the reveal
steps. The "Add puzzles" workflow then runs `npm run validate` and the content test on the result.

## The suggestion list

Two files make up the suggestion list:

- **`suggestions.json`**: the waiting suggestions. Each has an `id`, the complete `puzzle` (exactly
  the fields of `content/puzzles.json`, without `number`), the `company` entry, the classifier's
  `meaning` (answer, confidence, top four scores), the `euphemisms` found, the `facts` and their
  sources, `notes` (warnings) and the date it was `suggested`. `nextId` holds the next id; ids are
  never reused, so an id always names the same suggestion.
- **`proposed.txt`**: the source URL of every announcement ever suggested, one per line. A URL enters
  this file when its suggestion is made and never leaves it, so a dropped suggestion never returns.

`add IDS` moves suggestions from `suggestions.json` to the end of `content/puzzles.json`, numbered
after the last puzzle, with `verified: false` (or `true` with `--verified`), and adds their companies
to `content/companies.json`. `drop IDS` only removes them from `suggestions.json`.

On a computer, both files sit in `tools/puzzle-pipeline/` and git ignores them. The workflows keep
them on the branch `puzzle-suggestions`: `state.sh get` copies them from that branch before a run,
and `state.sh put` replaces the branch's single commit with the new files after it. `get` stops the
run when the branch exists but cannot be read, so a network error never leads to an empty list being
saved over the real one. Both workflows share the concurrency group `puzzle-suggestions`, so two runs
never change the list at the same time.

## Known limits

- **Few results.** Most company announcements are good news or product news, which the pipeline
  skips. Expect a handful of suggestions per week of announcements.
- **Masking misses names.** spaCy's small English model misses some product names and tags some
  ordinary words as products. Reveal steps always need a human look.
- **The classifier makes mistakes**, mostly between neighbouring meanings ("Layoffs" and "Closing
  locations" for a factory closure). Its confidence and top scores are in each suggestion.
- **Facts can be old.** Wikidata employee counts are sometimes several years old; the suggestion
  shows the year.
- **GDELT limits requests** to one every five seconds and blocks some networks entirely. When it
  refuses, the run carries on with the other sources.
- **Only English.** The sentence splitter, the euphemism list and the classifier work on English
  text.
