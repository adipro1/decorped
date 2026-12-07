# Puzzle pipeline

The puzzle pipeline is a Python tool that finds corporate euphemisms in recent company announcements
and turns them into complete puzzles. It never writes to `content/puzzles.json` on its own: it adds
**suggestions** to a list, and a person picks which suggestions to add. The game then shows puzzle N
of `content/puzzles.json` on day N (puzzle 1 on 10 December 2026), so added puzzles are played after
the ones already in the file.

The cycle, all run by hand from the GitHub **Actions** tab:

1. **Suggest puzzles** searches recent announcements and adds new suggestions to the list. The run's
   summary page shows every waiting suggestion with its id, quote, source, answer options and
   company facts.
2. **Add puzzles** takes the ids you pick (run it with both id fields empty to list the waiting
   suggestions again) (for example `3 5 8`), appends those puzzles to the end of
   `content/puzzles.json` in that order, adds their companies to `content/companies.json` and opens a
   pull request. It can also drop suggestions you do not want, which are then never suggested again.
3. You review the pull request with the [content guide](../../content/CONTENT_GUIDE.md) checklist
   and merge it.

## How it works

1. **Fetch.** The pipeline collects announcements of the brands in [`brands.toml`](brands.toml)
   from three sources:
   - **SEC EDGAR**: press releases (exhibit 99) attached to 8-K and 6-K filings. EDGAR full-text
     search finds the filings that contain a phrase from `edgar_phrases`, such as "workforce
     reduction" or "realignment".
   - **Newsroom feeds**: the official RSS/Atom feeds listed per brand.
   - **News outlets**: articles from the outlets in `news_domains`, found through the GDELT news
     search. From an article, the pipeline keeps only text inside quotation marks that the paragraph
     attributes to the company (a spokesperson, a statement, a memo, or the company's name with
     "said"), because the rest of an article is the outlet's own summary. A paragraph that mentions
     an analyst, a union, customers or another outside speaker is skipped.
2. **Pick the quote.** spaCy splits the text into sentences. A weighted phrase list
   (`euphemism.py`) scores each sentence: "streamline", "difficult decision" and "sunset" raise the
   score. Blunt words such as "layoffs" or "price increase", legal boilerplate and very short or
   long sentences set the score to zero, and each digit lowers it a little, because numbers make a
   sentence concrete. The quote is the best sentence, joined with the
   next one when that sentence also scores. A sentence that names the company, a product or a person
   never becomes a quote, because a quote cannot be masked.
3. **Classify.** A zero-shot classifier
   ([`MoritzLaurer/deberta-v3-large-zeroshot-v2.0`](https://huggingface.co/MoritzLaurer/deberta-v3-large-zeroshot-v2.0))
   reads the quote with three sentences of context on each side and scores the 12 meanings in
   `classify.py`. The top meaning becomes the answer, and the next three, which the model nearly
   chose, become the wrong options; a hash of the source URL and the quote places the answer at
   position 0–3.
   The pipeline skips the announcement when the classifier rates "nothing bad is happening" highest,
   or when the text mentions a death, an accident, violence or a disaster.
4. **Reveal steps.** Each step adds one neighbouring sentence to the quote, alternately after and
   before it, up to five steps. The masker replaces the company's name and aliases with `[COMPANY]`,
   as well as its stock ticker after an exchange name (as in "NASDAQ: XYZ"), and product names with `[PRODUCT]`. Product names come from `brands.toml`, from the
   company's subsidiaries and brands on Wikidata, and from spaCy's named-entity recognizer.
5. **Explain.** `explain.py` fills a one-sentence template for the meaning with numbers found near
   the quote, for example "The company cut about 1,200 jobs, roughly 10% of its staff."
6. **Company facts.** For a company not yet in `content/companies.json`, the pipeline reads the
   headquarters country, the founding year and the latest employee count from Wikidata, falling back
   to the English Wikipedia infobox for the employee count. The suggestion shows the Wikidata item
   and the year of the employee count, so the reviewer can check how current it is.
7. **Suggest.** The pipeline adds the best results (at most `--max-new`, the most euphemistic first)
   to the suggestion list, `suggestions.json`, and records each source URL in `proposed.txt` so the
   same announcement is never suggested twice.

## Run it locally

You need Python 3.12 or newer. From this folder:

```bash
python -m venv .venv
```

```bash
source .venv/bin/activate
```

```bash
pip install --index-url https://download.pytorch.org/whl/cpu torch==2.15.0
```

```bash
pip install -r requirements.txt
```

The SEC refuses requests without a contact address, so set one before searching EDGAR:

```bash
export PIPELINE_USER_AGENT="Decorped puzzle pipeline you@example.com"
```

Search the last seven days and add the best results to the suggestion list:

```bash
python -m puzzle_pipeline suggest
```

Add one announcement you found yourself (add `--news` for a news article, so only quoted text
counts):

```bash
python -m puzzle_pipeline from-url https://example.com/press-release --brand Nike --date 2026-12-01
```

Show the waiting suggestions, then add some to `content/puzzles.json` and drop others:

```bash
python -m puzzle_pipeline list
```

```bash
python -m puzzle_pipeline add 3 5 8
```

```bash
python -m puzzle_pipeline drop 4 6
```

The first `suggest` or `from-url` downloads the classifier model (about 850 MB) into
`~/.cache/huggingface`. Locally the suggestion list lives in `suggestions.json` and `proposed.txt`
in this folder (both ignored by git); the workflows keep their own list on the branch
`puzzle-suggestions`. To work on the workflows' list locally, copy it in first:

```bash
STATE_BRANCH=puzzle-suggestions ./state.sh get
```

| Option                             | Effect                                                                  |
| ---------------------------------- | ----------------------------------------------------------------------- |
| `suggest --days N`                 | Search announcements from today and the N days before (default 7).      |
| `suggest --max-new N`              | Add at most N suggestions (default 10).                                 |
| `suggest --sources edgar,rss,news` | Choose the sources.                                                     |
| `suggest --brand NAME`             | Only search this brand (repeatable).                                    |
| `suggest --dry-run`                | Print the suggestions without saving them.                              |
| `from-url URL --brand NAME --news` | Suggest from a news article, using only its quoted text.                |
| `list`                             | Show the waiting suggestions.                                           |
| `add IDS`                          | Append these suggestions to `content/puzzles.json`, in the order given. |
| `drop IDS`                         | Discard these suggestions; they are never suggested again.              |
| `add IDS --verified`               | Set `verified: true` on the added puzzles (only after checking them).   |
| `--suggestions FILE`               | Use another suggestion list (default `suggestions.json`).               |
| `--proposed FILE`                  | Use another list of suggested source URLs (default `proposed.txt`).     |
| `--report FILE`                    | Also append the Markdown output to FILE (the workflows' summary page).  |
| `--model NAME`                     | Use another zero-shot model from Hugging Face.                          |
| `--no-prettier`                    | Leave the JSON unformatted after `add` (run `npm run format` later).    |

## Tests

```bash
pip install -r requirements-test.txt
```

```bash
python -m pytest -q
```

The tests use a fake classifier and fictional companies only, so they need no model download and
contain no real company quotes. CI runs them in the `pipeline tests` job.

## Setting up the workflows

The workflows "Suggest puzzles" (`.github/workflows/puzzle-suggest.yml`) and "Add puzzles"
(`.github/workflows/puzzle-add.yml`) need these repository settings:

1. **A contact for the SEC**: under Settings → Secrets and variables → Actions → Variables, add
   `PIPELINE_USER_AGENT` with a value such as `Decorped puzzle pipeline you@example.com`. Without
   it, "Suggest puzzles" skips SEC filings and uses only feeds and news.
2. **Permission to open pull requests**: under Settings → Actions → General → Workflow permissions,
   tick "Allow GitHub Actions to create and approve pull requests".
3. **Optional: a token that starts CI.** GitHub does not run other workflows on a pull request that
   the default `GITHUB_TOKEN` opened, so the CI check never starts on the "Add puzzles" pull request.
   That workflow runs `prettier --check`, `npm run validate` and the content test itself before
   pushing. To get the normal CI check as well, add a fine-grained personal access token with
   "Contents" and "Pull requests" write access as the secret `PIPELINE_TOKEN`.

Both workflows store the suggestion list on the branch `puzzle-suggestions` with `state.sh`, which
replaces that branch's single commit on every run. They share a concurrency group, so two runs never
change the list at the same time.

## Changing what it looks for

- **Brands**: add a `[[brand]]` to `brands.toml`. `industry` must be one of the `INDUSTRIES` in
  `src/shared/types.ts`; the pipeline reads that list from the file, so the two never drift apart.
- **Euphemisms**: edit `LEXICON` (phrase → weight) and `BLUNT` in `puzzle_pipeline/euphemism.py`.
- **Meanings**: edit `MEANINGS` in `puzzle_pipeline/classify.py` and add a matching template to
  `TEMPLATES` in `puzzle_pipeline/explain.py`; a test checks that every meaning has a template.
