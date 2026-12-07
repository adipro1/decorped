# Puzzle pipeline

The puzzle pipeline is a Python tool that finds corporate euphemisms in new company announcements and
turns them into complete puzzle candidates for `content/puzzles.json`. A GitHub Actions workflow
(`.github/workflows/puzzle-pipeline.yml`) runs it every day and opens one pull request with the
candidates. Every candidate has `verified: false`; a person reviews the pull request, checks each
puzzle against the [content guide](../../content/CONTENT_GUIDE.md), sets `verified: true` and merges.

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
   to the English Wikipedia infobox for the employee count. The pull request body names the
   Wikidata item and the year of the employee count, so the reviewer can check how current it is.
7. **Write.** The pipeline appends the best candidates (at most `--max-new`, one per company) to the
   end of `content/puzzles.json`, adds new companies, formats both files with Prettier and writes a
   Markdown report, which becomes the pull request body.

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

Search the last two days and print the candidates without changing any file:

```bash
python -m puzzle_pipeline --dry-run run --days 2
```

Build a puzzle from one announcement you found yourself (add `--news` for a news article, so only
quoted text counts):

```bash
python -m puzzle_pipeline from-url https://example.com/press-release --brand Nike --date 2026-12-01
```

Without `--dry-run`, both commands write to `content/puzzles.json` and `content/companies.json`.
The first run downloads the classifier model (about 850 MB) into `~/.cache/huggingface`.

| Option                                    | Effect                                                                             |
| ----------------------------------------- | ---------------------------------------------------------------------------------- |
| `run --days N`                            | Search announcements from today and the N days before (default 2).                 |
| `run --max-new N`                         | Add at most N puzzles (default 3).                                                 |
| `run --sources edgar,rss,news`            | Choose the sources.                                                                |
| `run --brand NAME`                        | Only search this brand (repeatable).                                               |
| `--report FILE`                           | Write the Markdown report.                                                         |
| `--model NAME`                            | Use another zero-shot model from Hugging Face.                                     |
| `--proposed FILE`                         | Skip source URLs listed in FILE, and add the new ones to it.                       |
| `--no-prettier`                           | Leave the JSON unformatted (run `npm run format` later).                           |
| `run --carry-puzzles / --carry-companies` | Keep puzzles from an earlier, unmerged candidates branch (the workflow uses this). |

## Tests

```bash
pip install -r requirements-test.txt
```

```bash
python -m pytest -q
```

The tests use a fake classifier and fictional companies only, so they need no model download and
contain no real company quotes. CI runs them in the `pipeline tests` job.

## Setting up the daily workflow

The workflow needs three things in the GitHub repository settings:

1. **A contact for the SEC**: under Settings → Secrets and variables → Actions → Variables, add
   `PIPELINE_USER_AGENT` with a value such as `Decorped puzzle pipeline you@example.com`. Without
   it, the pipeline skips EDGAR and uses only feeds and news.
2. **Permission to open pull requests**: under Settings → Actions → General → Workflow permissions,
   tick "Allow GitHub Actions to create and approve pull requests".
3. **Optional: a token that starts CI.** GitHub does not run other workflows on a pull request that
   the default `GITHUB_TOKEN` opened, so the CI check never starts on the candidates pull request.
   The workflow itself runs `prettier --check`, `npm run validate` and the content test before
   pushing. To get the normal CI check as well, add a fine-grained personal access token with
   "Contents" and "Pull requests" write access as the secret `PIPELINE_TOKEN`.

Run it by hand from the Actions tab ("Puzzle pipeline" → "Run workflow").

## The candidates pull request

All candidates collect in one pull request from the branch `bot/puzzle-candidates`. Each run starts
from `main`, re-adds the puzzles still waiting on that branch (renumbered after the last puzzle on
`main`, with any edits a reviewer made to them), adds new candidates and force-pushes the branch. So
daily runs never conflict with each other or with puzzles added by hand.

To review: edit the puzzles on the branch, delete the ones you do not want (renumber the rest), set
`verified: true` on the ones that pass the checklist, and merge. Only commit changes to
`content/puzzles.json` and `content/companies.json` on that branch, because the next run replaces
everything else on it.

A deleted candidate does not come back: the pipeline records the source URL of every candidate it
proposes in [`proposed.txt`](proposed.txt) (option `--proposed`) and skips those announcements in
later runs. The workflow keeps that file on the candidates branch, and it reaches `main` when the
pull request is merged.

## Changing what it looks for

- **Brands**: add a `[[brand]]` to `brands.toml`. `industry` must be one of the `INDUSTRIES` in
  `src/shared/types.ts`; the pipeline reads that list from the file, so the two never drift apart.
- **Euphemisms**: edit `LEXICON` (phrase → weight) and `BLUNT` in `puzzle_pipeline/euphemism.py`.
- **Meanings**: edit `MEANINGS` in `puzzle_pipeline/classify.py` and add a matching template to
  `TEMPLATES` in `puzzle_pipeline/explain.py`; a test checks that every meaning has a template.
