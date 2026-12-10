# How the puzzle pipeline works

This page describes what the pipeline does with an announcement, step by step, and where each step
lives in the code. All modules are in `tools/puzzle-pipeline/puzzle_pipeline/`.

```mermaid
flowchart LR
    A[SEC filings<br/>newsroom feeds<br/>news articles] --> B[Fetch<br/>sources/]
    B --> C[Pick the quote<br/>topics.py, euphemism.py]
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

The steps are numbered by what they produce, but `suggest` runs the cheap ones first, because most
announcements are good news and drop out early. It first skips the announcements an earlier run
turned down (see [the suggestion list](#the-suggestion-list)); then it picks a quote for every other
announcement without network or classifier (`Builder.prepare`, step 2 with the names in
`brands.toml`); then it looks up the company facts (step 6) of the brands still in, all at the same
time; then, one announcement at a time, it builds the reveal steps (step 4) and only then runs the
classifier (step 3), the slowest step. The log names each stage with its duration, and each
announcement the classifier reads.

## 1. Fetch

The pipeline reads announcements of the brands listed in [`brands.toml`](../brands.toml): about 140
companies teenagers know, each with a game industry, an optional US stock ticker, aliases, product
names and newsroom feeds. `suggest --days N` reads announcements from today and the N days before.

| Source                | Module             | What it reads                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| --------------------- | ------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `edgar`: SEC EDGAR    | `sources/edgar.py` | Every Form 8-K and 6-K that a watched company filed in the searched days. The SEC's ticker list maps each brand's ticker to its SEC company number (CIK), and the company's filing list on EDGAR names its recent filings. From each filing the pipeline reads the press releases attached as "exhibit 99". It also reads the form's own text when that text is the announcement: a 6-K without exhibits, and an 8-K for item 1.05 (a cybersecurity incident) or item 2.05 (the costs of closing sites or cutting jobs). Needs `PIPELINE_USER_AGENT` ([setup](setup.md#1-a-contact-for-the-sec)).                                                                                                                                                                                                                                                                                                         |
| `rss`: newsroom feeds | `sources/rss.py`   | Every post in the RSS/Atom feeds listed under `feeds` for a brand, such as a company's official newsroom.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| `news`: news articles | `sources/news.py`  | Articles from the outlets in `news_domains` (BBC, The Guardian, The Verge, TechCrunch, Variety, …) found through Bing News. For each brand the pipeline runs one search per entry of `news_queries`, such as `"Spotify" (layoffs OR "job cuts" OR restructuring OR workforce)`, because companies write euphemisms about bad news. An article must name the brand. Only text inside quotation marks counts, and only when its paragraph attributes it to the company: a spokesperson, a statement, a memo, the CEO, or the company's name with "said". A paragraph that is itself one quotation, as when an article reproduces a memo, takes its attribution from the paragraph before it. Paragraphs that mention an analyst, a union, customers or another outside speaker are skipped. The rest of the article tells the pipeline what the news is about (step 2) and gives the reveal steps (step 4). |

`documents.py` turns each web page into paragraphs with [trafilatura](https://trafilatura.readthedocs.io/),
which drops menus, tables and footers, and collapses line breaks into single spaces. It changes no
words. spaCy (`en_core_web_sm`) splits the paragraphs into sentences; a sentence never spans two
paragraphs.

`http.py` downloads many pages at the same time, so a run spends its time waiting on many sites at
once instead of one after another. The three sources also run at the same time, and the classifier
model loads in the background meanwhile. To stay polite, `http.py` limits each site to four requests
at a time (two for Bing) and spaces requests to some sites: the SEC gets at most ten per second
across all its hosts, its published limit. A request times out after 20 seconds without an answer.
Failed requests are retried up to three times, but a timeout is not retried. A site that fails at
least three requests, and at least as many as it answers, is skipped for the rest of the run, so one
site that hangs cannot hold up the others.

`http.py` also names the pipeline in the User-Agent header of every request. Requests to the SEC
carry the contact from `PIPELINE_USER_AGENT`; requests to every other site carry only "Decorped
puzzle pipeline" and the repository URL, so the email address goes to the SEC alone.

## 2. Pick the quote

A good puzzle quote talks about bad news without saying it. Companies find endless ways to do that,
but the news itself is usually stated plainly somewhere: in a headline ("Intel cuts more jobs"), in
the article around a quote, or in the announcement's own text ("around 400 colleagues"). So the
pipeline first looks for the plain words, then for the sentence that avoids them.

**Plain words.** `topics.py` lists, for each meaning of step 3, the words that state it (`PLAIN`):
"layoffs", "job cuts", "400 employees", "5% of our workforce" for layoffs; "shut down" and "sunset"
for a service shutting down; "breach" and "hackers" for a data breach; "outage" for a service outage;
and so on. An announcement is about bad news (`states_bad_news`) when its title contains such words,
or when two sentences of its text do and they either state the same meaning or stand at most three
sentences apart (`NEARBY`). A single plain sentence in a long post is often a side remark ("a delay in
the supply chain"), and so are two about different meanings pages apart ("this doesn't imply layoffs",
"she proposes to delay the launch"), while a real announcement repeats its news or states it in one
place. In an SEC filing, figures and accounting notes always contain
words such as "decline" and "loss", so there the words for falling profits do not count, and neither
do sentences with boilerplate (see below): a filing is about bad news only when it plainly states
another meaning, such as layoffs or closures (`build.plain_rules`).

**Softening phrases.** `euphemism.py` scores each sentence with a weighted phrase list (`LEXICON`).
Softening phrases raise the score: "right-size", "difficult decision" and "saying goodbye" add 4,
"streamline", "realign", "organizational changes", "continually assess" and "supply constraints" add
3, "efficiencies", "these steps" and "lessons" add 2, and so on. The score is 0 for a sentence that:

- has fewer than 8 or more than 45 words;
- states bad news in plain words (any pattern of `topics.PLAIN`, or `BLUNT`: "fired employees",
  "sacked"): such a sentence gives its meaning away;
- contains legal or formatting boilerplate (`BOILERPLATE`: "forward-looking statements", "pursuant
  to", "Exhibit", links, email addresses, "such statements") or the accounting terms of an earnings
  release's footnotes ("stock-based compensation", "impairment", "net income", "tax benefits"), or
  the standard wording around earnings figures: risk-factor bullets ("•", "our ability to") and the
  definitions of adjusted measures ("excluding", "non-recurring", "management believes", "useful for
  investors", "organic revenue");
- ends with a colon, or starts with a lowercase letter. A news article often quotes part of a
  statement ("…said the change would “simplify how you manage your smart home”"), so in news articles
  such a fragment may score; the suggestion then carries the warning "part of a longer statement".

Each digit lowers the score by 0.15, because numbers make a sentence concrete, the opposite of a
euphemism.

**The quote** is the best-scoring sentence with a score of at least 3 in an announcement about bad
news, or at least 4 elsewhere (`MIN_SCORE_IN_BAD_NEWS`, `MIN_SCORE`). In bad news, a milder
euphemism most likely softens that news; in the many product and marketing posts, a sentence needs
more softening phrases to count. When the sentence before or after also scores at least 2, the first
of the two ends with end punctuation, the second does not start in lower case, and both together stay
within 60 words, the quote is both sentences; two separate quoted fragments are never joined. Before
splitting an announcement into sentences, the pipeline adds up the weights of all phrases found
anywhere in it (`could_score`); when the sum stays below the score a quote needs, no sentence can
reach it, and the announcement is skipped at once. A sentence that names the company or one of its
products, or that contains any person or organisation name spaCy recognises, never becomes a quote:
the quote is shown to players before they guess the company, and it cannot be masked.

When a cut leaves a quotation mark unmatched at the start or end of the quote (the closing mark of a
statement often falls in a later sentence), `trim_quote_marks` removes that one mark. Every other
character stays exactly as in the source.

## 3. Filter and classify

`classify.py` uses a zero-shot classifier,
[`MoritzLaurer/deberta-v3-large-zeroshot-v2.0`](https://huggingface.co/MoritzLaurer/deberta-v3-large-zeroshot-v2.0),
which rates how well the text supports each statement of the form "This announcement means that …".
It compares the text with all statements in one batch (`BATCH_SIZE`), and computes with 32-bit
numbers. The model file stores 16-bit ones, and a CPU without native 16-bit arithmetic, such as a
GitHub runner's, computes with those about six times slower, with the same answers.

The model reads plain facts well but cannot decode a euphemism: it rates "we continually assess our
workforce to ensure priorities and resources are appropriately aligned" as unrelated to job cuts. So
in an announcement about bad news it reads the title and the first three sentences that state the
news plainly (`topics.plain_sentences`). Elsewhere it reads the quote with up to three sentences of
context on each side.

**Tragedy filter.** The pipeline skips the announcement when any of its text contains a word such as
"died", "killed", "injured", "crash", "shooting" or "earthquake" (`TRAGEDY_WORDS`), or when the
classifier rates "someone died", "an accident or injury", "violence or a shooting" or "a natural
disaster" at 0.6 or more. Two kinds of text do not count for the word check: business and software
phrases that use such a word figuratively (`FIGURATIVE`: "bidding war", "price war", "one shot",
"app crash"), and sentences with boilerplate, such as a risk factor that lists "war or hostility".

**Meaning.** The classifier then scores the 14 meanings below, plus "nothing bad is happening; it is
good news or a normal update".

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
| Event cancelled         | an event, show or festival is being cancelled             |
| Service outage          | an app or online service stopped working for many people  |

When the announcement states bad news in plain words, the answer is the meaning among those stated
(`topics.stated`) that the model rates highest; otherwise it is the model's top meaning. When "nothing
bad is happening" scores above the answer, the announcement is skipped as good news. The three other meanings the model rated highest become the wrong
options, so they are plausible by construction. A hash of the source URL and the quote places the
answer at position 0, 1, 2 or 3, so the position varies between puzzles but stays the same when the
same announcement is built again. When the answer scores below 0.3 (`MIN_CONFIDENCE`), the answer is
mostly wrong, so the announcement is skipped as "unclear meaning". An SEC filing needs 0.6
(`MIN_CONFIDENCE_IN_FILINGS`): a quarterly report often mentions a closure or a delay in passing, and
the answer such a side remark gives is weak.

## 4. Reveal steps

`build.py` builds up to five reveal steps. Each step is the quote plus one more neighbouring sentence
than the step before, alternately the sentence after and the sentence before. For a news article the
neighbours are the article's own sentences around the quoted words, since the company's quoted words
alone are often only one or two sentences. Such a suggestion carries a warning, because the
content guide asks for excerpts of the announcement itself. When the sentence on
one side would make the step longer than 110 words, the step takes the sentence on the other side;
when neither fits, the list ends. Fewer than three steps skips the announcement as too short.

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
price increases and data breaches it looks for numbers, such as "approximately 1,200 employees" or "10%
of our workforce", first in the quote and only when the quote has none within eight sentences on
either side of it, and uses them: "The company cut about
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
missing, the announcement is skipped with "Wikidata has no …", or with "the Wikidata lookup failed"
when Wikidata did not answer. The `industry` always comes from
`brands.toml`, because it is a game category, not a fact. The suggestion records the Wikidata link,
the employee count, its year and its source, so a reviewer can judge how current it is.

A `review` field in `brands.toml` marks a fact the lookup got wrong, may have got wrong (for example
a founding year that is the year of a later merger), or could not find. The suggestion then carries
the warning "company facts to check", and the `companies` command leaves the brand out of
`content/companies.json` until a person fixes the fact and removes the field.

## 7. Choose and save

From one `suggest` run, the pipeline keeps the best results, at most `--max-new`: results with the
fewest warnings first, then the highest euphemism score, then the most confident. It skips results whose source or
quote is already in `puzzles.json` or in the suggestion list, so two feeds carrying the same
statement give one suggestion. Two quotes of one company whose first eight words match
(`STATEMENT_WORDS`) are one statement too, as when a news article quotes the company's memo with a
word changed; the better-ranked one stays, which is the company's own copy, since news results carry
a warning. Likewise one company's results with the same meaning within 14 days (`STORY_DAYS`) report
one story, since several outlets report the same news. Both checks also compare each result with the
suggestions waiting in the list and the puzzles in `puzzles.json`, so a later run does not suggest a
story again from another outlet ("same news as suggestion 3"). Results beyond the limit are not
recorded, so a later run can still offer them.

Before a suggestion is saved, and again before `add` writes a puzzle, `content.py` runs the checks of
`scripts/content-rules.ts` that the pipeline could fail: four different options, an answer in range,
an `https` source, at least one reveal step, and no company name or alias in the quote or the reveal
steps. `npm run check` and the CI check on the pull request then run `npm run validate` and the
content test on the result.

## The suggestion list

Three files make up the suggestion list:

- **`suggestions.json`**: the waiting suggestions. Each has an `id`, the complete `puzzle` (exactly
  the fields of `content/puzzles.json`, without `number`), the `company` entry, the classifier's
  `meaning` (answer, confidence, top four scores), the `euphemisms` found, the meanings the text
  `stated` plainly, the `facts` and their
  sources, `notes` (warnings) and the date it was `suggested`. `nextId` holds the next id; ids are
  never reused, so an id always names the same suggestion.
- **`proposed.txt`**: the source URL of every announcement ever suggested, one per line. A URL enters
  this file when its suggestion is made and never leaves it, so a dropped suggestion never returns.
- **`checked.json`**: the announcements `suggest` turned down after reading them with the classifier
  or checking their quote, with the reason, so the next run skips them instead of reading them again.
  Daily runs search overlapping days, so most of the announcements the classifier would read were
  already read the day before. The quick checks of step 2 cost little and are not remembered. A reason a later run may change (a failed Wikidata lookup, facts missing from
  `brands.toml`) is not recorded, and neither are results beyond `--max-new`. A repeat of a
  statement or story (step 7) is recorded. Entries older than 120
  days are dropped. `VERSION` in `checked.py` marks the rules a file was written with: raise it with
  any change that could accept an announcement turned down before, and the next run checks
  everything again. `from-url` ignores the file and the repeat check of step 7, since a person
  chose its page.

`add IDS` moves suggestions from `suggestions.json` to the end of `content/puzzles.json`, numbered
after the last puzzle, with `verified: false` (or `true` with `--verified`), and adds their companies
to `content/companies.json`. `drop IDS` only removes them from `suggestions.json`, and so does
`drop-listed`, for the ids on the "Drops:" lines of a merged pull request.

On a computer, the files sit in `tools/puzzle-pipeline/` and git ignores them. The workflows keep
them on the branch `puzzle-suggestions`: `state.sh get` copies them from that branch before a run,
and `state.sh put` replaces the branch's single commit with the new files after it. `get` stops the
run when the branch exists but cannot be read, so a network error never leads to an empty list being
saved over the real one. Both workflows share the concurrency group `puzzle-suggestions`, so two runs
never change the list at the same time.

## Known limits

- **Few results.** Most company announcements are good news or product news, which the pipeline
  skips. A 30-day search of about 140 brands in December 2026 found about 550 announcements, of
  which a few dozen were bad news.
- **Masking misses names.** spaCy's small English model misses some product names and tags some
  ordinary words as products. Reveal steps always need a human look.
- **The classifier makes mistakes**, mostly between neighbouring meanings ("Layoffs" and "Closing
  locations" for a factory closure). Its confidence and top scores are in each suggestion.
- **Facts can be old.** Wikidata employee counts are sometimes several years old; the suggestion
  shows the year.
- **Bing News returns about a dozen articles per search**, so each brand gets several topic
  searches (`news_queries`). Articles from outlets outside `news_domains`, and outlets that refuse
  automated requests (Reuters, AP, CNBC, Axios), are not read.
- **News quotes need checking.** A news article may quote a statement in part, and its reveal steps
  are the reporter's sentences around the quote; both carry a warning.
- **New ways of softening news.** A sentence scores only through `LEXICON` phrases. A euphemism made
  of other words is missed; add its phrases to `LEXICON` when you find one.
- **Only English.** The sentence splitter, the euphemism list and the classifier work on English
  text.
