# Developing the puzzle pipeline

This guide covers running the pipeline on your own computer, its commands, its tests, and how to
change what it looks for. [How it works](how-it-works.md) explains what each step does.

## Install

You need Python 3.12 or newer (`.python-version` pins 3.12 for the workflows) and, for `add`, the
repository's Node setup (`npm ci` in the repository root), which formats the JSON with Prettier.
From `tools/puzzle-pipeline/`:

```bash
python -m venv .venv
```

```bash
source .venv/bin/activate
```

PyTorch comes from its CPU-only index, which is much smaller than the default download:

```bash
pip install --index-url https://download.pytorch.org/whl/cpu torch==2.15.0
```

```bash
pip install -r requirements.txt
```

The first `suggest` or `from-url` downloads the classifier model (about 850 MB) into
`~/.cache/huggingface`.

| File                    | Contents                                                                                      |
| ----------------------- | --------------------------------------------------------------------------------------------- |
| `requirements-base.txt` | Fetching and text processing: requests, feedparser, trafilatura, spaCy and its English model. |
| `requirements-ml.txt`   | The classifier: transformers and the tokenizer packages (PyTorch is installed separately).    |
| `requirements.txt`      | Both of the above: everything `suggest` needs.                                                |
| `requirements-test.txt` | The base set plus pytest. The tests need no classifier.                                       |

`list`, `add`, `drop`, `drop-listed` and `companies` need only `requirements-base.txt`; the "Drop
suggestions" workflow installs just that.

Set a contact address before searching SEC filings ([why](setup.md#1-a-contact-for-the-sec)):

```bash
export PIPELINE_USER_AGENT="Decorped puzzle pipeline you@example.com"
```

## Commands

Run every command from `tools/puzzle-pipeline/` as `python -m puzzle_pipeline [OPTIONS] COMMAND`.
Options before the command apply to all commands.

### Search for suggestions

```bash
python -m puzzle_pipeline suggest
```

| Option                     | Effect                                                                                  |
| -------------------------- | --------------------------------------------------------------------------------------- |
| `--days N`                 | Search announcements from today and the N days before (default 7).                      |
| `--max-new N`              | Add at most N suggestions (default 10).                                                 |
| `--sources edgar,rss,news` | Choose the sources (default: all three).                                                |
| `--brand NAME`             | Only search this brand; repeat for several. A name, alias or ticker from `brands.toml`. |
| `--dry-run`                | Print the suggestions without saving them.                                              |

The output lists every waiting suggestion, newest marked "(new)", followed by the announcements it
skipped and why.

### Build one puzzle from a link

```bash
python -m puzzle_pipeline from-url https://example.com/press-release --brand Nike --date 2026-12-01
```

| Option         | Effect                                                                      |
| -------------- | --------------------------------------------------------------------------- |
| `--brand NAME` | Required: the brand from `brands.toml` that made the statement.             |
| `--date DATE`  | The announcement's date, `YYYY-MM-DD` (default: today).                     |
| `--title TEXT` | The source title shown on the end screen (default: the page's title).       |
| `--news`       | The page is a news article: use only quoted text attributed to the company. |
| `--dry-run`    | Print the suggestion without saving it.                                     |

The brand must be in `brands.toml`; add it there first if it is missing.

### Manage the list

```bash
python -m puzzle_pipeline list
```

```bash
python -m puzzle_pipeline add 7 3 9
```

```bash
python -m puzzle_pipeline drop 4 6
```

`add` appends the suggestions to the end of `content/puzzles.json` in the order given, adds new
companies to `content/companies.json`, formats both with Prettier and removes the suggestions from
the list. `add --verified` sets `verified: true`; use it only after checking each puzzle against its
source. Ids may be separated by spaces or commas; each id may appear only once. `add` changes your
local copy of the list only (fetch it with `state.sh get`); the stored list loses the suggestions
when the pull request with their "Drops:" line is merged.

```bash
python -m puzzle_pipeline drop-listed pr-description.md --check
```

`drop-listed` drops the suggestions on the "Drops: 3, 5" lines of a pull request description;
`--check` only fails when a listed id is not waiting. The "Drop suggestions" workflow runs it with
`--check` on every pull request and without it after a merge. After a merge, ids already gone are
reported and skipped.

### Add the watched brands as companies players can guess

```bash
python -m puzzle_pipeline companies
```

`companies` adds every brand of `brands.toml` that `content/companies.json` lacks, so round 2 offers
more companies than the puzzles' answers. The facts come from the same lookup as a suggestion's
company (step 6 of [how it works](how-it-works.md)). A brand with an incomplete fact, or with a
`review` field in `brands.toml`, is left out and listed in the output. Check the added facts before
the site goes live: they come from Wikidata and Wikipedia, not from a person.

### Options for every command

| Option               | Effect                                                                           |
| -------------------- | -------------------------------------------------------------------------------- |
| `--suggestions FILE` | The suggestion list (default `suggestions.json` in this folder).                 |
| `--proposed FILE`    | The list of source URLs suggested before (default `proposed.txt`).               |
| `--checked FILE`     | Announcements earlier runs turned down (default `checked.json`; `suggest` only). |
| `--report FILE`      | Also append the Markdown output to FILE (the workflows use the run summary).     |
| `--model NAME`       | Another zero-shot model from Hugging Face.                                       |
| `--brands FILE`      | Another brand list (default `brands.toml`).                                      |
| `--repo-root DIR`    | The repository checkout to read and write (default: the one this tool is in).    |
| `--no-prettier`      | Leave the JSON unformatted after `add`; run `npm run format` later.              |
| `-v`, `--verbose`    | Log every step.                                                                  |

### Working on the workflows' list

The workflows keep their suggestion list on the branch `puzzle-suggestions`
([details](how-it-works.md#the-suggestion-list)); your local `suggestions.json` is separate. To copy
the workflows' list to your computer, run from the repository root:

```bash
tools/puzzle-pipeline/state.sh get
```

Do not run `state.sh put` by hand: it overwrites the stored list.

## Tests

```bash
pip install -r requirements-test.txt
```

```bash
python -m pytest -q
```

The tests use a fake classifier, so they need no model download, and only fictional companies
("Example Corp A") and fictional sentences: never put a real company quote in a test. The CI job
`pipeline tests` runs them on every pull request.

| Test file           | Covers                                                                                                                |
| ------------------- | --------------------------------------------------------------------------------------------------------------------- |
| `test_euphemism.py` | Sentence scoring, quote choice, trimming unmatched quotation marks.                                                   |
| `test_topics.py`    | Plain words for bad news: what a headline states, blunt sentences.                                                    |
| `test_mask.py`      | `[COMPANY]` and `[PRODUCT]` masking.                                                                                  |
| `test_build.py`     | A whole puzzle from one announcement, and the skip reasons.                                                           |
| `test_classify.py`  | Answer and wrong options, answer position, good-news and tragedy filters.                                             |
| `test_explain.py`   | Explanation templates and the numbers they pick up.                                                                   |
| `test_wikidata.py`  | Picking facts from Wikidata rows, employee bands, Wikipedia infoboxes.                                                |
| `test_content.py`   | Company ids, puzzle numbering, the remembered source URLs, content checks.                                            |
| `test_cli.py`       | The `from-url` → `add` / `drop` cycle, the list commands, failing sources, announcements turned down in earlier runs. |
| `test_sources.py`   | News search and quote attribution, EDGAR filing lists and indexes, feeds.                                             |
| `test_http.py`      | Contact header, concurrent fetching, skipping a failing site, pacing.                                                 |
| `test_config.py`    | `brands.toml` and reading `INDUSTRIES` from `src/shared/types.ts`.                                                    |

## Code map

| Module             | Job                                                                                               |
| ------------------ | ------------------------------------------------------------------------------------------------- |
| `cli.py`           | Command line; runs the sources, the builder and the suggestion list.                              |
| `config.py`        | Loads `brands.toml`; reads `INDUSTRIES` and `MEANING_OPTION_COUNT` from `src/shared/types.ts`.    |
| `http.py`          | Concurrent fetching: contact header, retries, per-site pacing and limits, skipping failing sites. |
| `documents.py`     | The `Document` type, HTML to paragraphs, sentence splitting, ports of `plain()` and `mentions()`. |
| `sources/edgar.py` | SEC EDGAR filing lists, filing indexes, exhibit and form download.                                |
| `sources/rss.py`   | Newsroom feeds.                                                                                   |
| `sources/news.py`  | Bing News search and quoted-text extraction.                                                      |
| `topics.py`        | Plain words for bad news, per meaning: what a document states, which sentences are too blunt.     |
| `euphemism.py`     | Sentence scoring and quote choice.                                                                |
| `classify.py`      | Zero-shot classifier, meanings, tragedy filter.                                                   |
| `mask.py`          | `[COMPANY]` / `[PRODUCT]` masking.                                                                |
| `explain.py`       | `meaningExplained` templates.                                                                     |
| `wikidata.py`      | Company facts from Wikidata and Wikipedia.                                                        |
| `build.py`         | Turns one announcement into a puzzle (`Builder.build`) or a `Skip` with a reason.                 |
| `checked.py`       | `checked.json`: announcements earlier runs turned down.                                           |
| `content.py`       | Reads and writes `content/*.json`; the content checks; the remembered source URLs.                |
| `suggestions.py`   | The suggestion list and its Markdown view.                                                        |
| `state.sh`         | Copies the suggestion list and `checked.json` to and from the `puzzle-suggestions` branch.        |

The pipeline reads the game's own definitions instead of copying them: `INDUSTRIES` and
`MEANING_OPTION_COUNT` come from `src/shared/types.ts` at start-up, and `documents.plain()` and
`mentions()` follow `scripts/content-rules.ts`. When those files change, run the tests.

## Changing what it looks for

- **Brands**: add a `[[brand]]` entry to `brands.toml`. The comments at the top of that file explain
  every field. `industry` must be one of the `INDUSTRIES` in `src/shared/types.ts`. Add newsroom
  feeds only after checking that the URL returns RSS or Atom.
- **News searches**: `news_queries` in `brands.toml`. Each query costs one Bing request per brand
  and run.
- **News outlets**: `news_domains` in `brands.toml`. Add only outlets whose articles open without a
  login and that answer automated requests.
- **Euphemisms**: `LEXICON` (phrase → weight) and `BLUNT` (plain words that belong to no meaning) in
  `puzzle_pipeline/euphemism.py`. A phrase
  is a regular expression matched at the start of a word, so `streamlin` matches "streamline" and
  "streamlining". `MIN_SCORE` sets how euphemistic a quote must be, and `MIN_SCORE_IN_BAD_NEWS` the
  lower bar for announcements that state bad news plainly (`topics.states_bad_news`).
- **Plain words for bad news**: `PLAIN` in `puzzle_pipeline/topics.py`, one pattern per meaning. They
  find what an announcement is about, and no quote may contain them. Keep `news_queries` in
  `brands.toml` close to them, since the news searches look for the same news.
- **Wording that is never a quote**: `BOILERPLATE` in `puzzle_pipeline/euphemism.py` (legal text,
  accounting notes, the standard wording of earnings releases). The tragedy check ignores sentences
  that match it, and phrases in `FIGURATIVE` in `puzzle_pipeline/classify.py` ("bidding war", "app
  crash").
- **Any change to what gets accepted** (`LEXICON`, `PLAIN`, `BOILERPLATE`, `FIGURATIVE`, the scores,
  `MEANINGS`, the model): raise
  `VERSION` in `puzzle_pipeline/checked.py`, so the next run reads again the announcements earlier
  runs turned down.
- **Speed and politeness**: `SITE_DELAY`, `PER_SITE`, `TIMEOUT` and `MAX_HOST_FAILURES` in
  `puzzle_pipeline/http.py`.
- **Meanings**: `MEANINGS` in `puzzle_pipeline/classify.py` maps the option players see to the
  statement the classifier tests. Add a matching template to `TEMPLATES` in `explain.py`; a test
  checks that every meaning has one. Keep at least four meanings.
- **Classifier**: `--model` tries another zero-shot model without code changes; `DEFAULT_MODEL` in
  `classify.py` changes it for good (update the cache key in `.github/workflows/puzzle-suggest.yml`
  too).
