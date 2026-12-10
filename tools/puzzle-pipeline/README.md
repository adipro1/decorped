# Puzzle pipeline

The puzzle pipeline is a Python tool that finds corporate euphemisms in recent company announcements
and turns them into complete Decorped puzzles. It never changes the game on its own: it adds
**suggestions** to a list, and a person picks which ones go into `content/puzzles.json`. The game
shows puzzle N of that file on day N (puzzle 1 on 10 December 2026), so added puzzles are played
after the ones already there.

The cycle runs by hand from the repository's GitHub **Actions** tab:

1. **Suggest puzzles** reads recent announcements from about 140 brands teenagers know, from the US, Europe and Asia (SEC filings,
   company newsrooms, news articles quoting the companies) and adds the best euphemisms to the
   suggestion list. The run's summary shows every waiting suggestion with its id, quote, source,
   answer options and company facts.
2. You add the ids you pick to `content/puzzles.json` in a pull request, with the `add` command and
   any fixes, and list them on a "Drops: 3, 5" line of its description. You check it against the
   [content guide](../../content/CONTENT_GUIDE.md) and merge.
3. **Drop suggestions** checks the "Drops:" line while the pull request is open and drops those
   suggestions once it is merged. Run by hand, it discards suggestions you never want to see again.

For each suggestion the pipeline finds what bad news an announcement is about from its plain words
(a headline such as "X cuts 400 jobs"), copies word for word the company's sentence that talks
around it, builds reveal steps with `[COMPANY]` and `[PRODUCT]` masking, lets a zero-shot classifier
confirm the answer and choose three plausible wrong options, writes the one-sentence explanation, and reads the company's country,
founding year and size from Wikidata. It skips good news and anything about deaths, accidents or
violence.

## Documentation

| Page                                       | For                                                                                         |
| ------------------------------------------ | ------------------------------------------------------------------------------------------- |
| [Using the pipeline](docs/using.md)        | Whoever adds puzzles: running the workflows, choosing suggestions, the pull request.        |
| [Setup](docs/setup.md)                     | Repository admins: the settings the workflows need, and what the SEC is.                    |
| [How it works](docs/how-it-works.md)       | Everyone curious: each step from announcement to puzzle, the suggestion list, known limits. |
| [Development](docs/development.md)         | Developers: running it locally, all commands and options, tests, code map, tuning.          |
| [Troubleshooting](docs/troubleshooting.md) | Error messages and empty runs, with their causes and fixes.                                 |

## Quick start on your own computer

From this folder, with Python 3.12 or newer:

```bash
python -m venv .venv && source .venv/bin/activate
```

```bash
pip install --index-url https://download.pytorch.org/whl/cpu torch==2.15.0 && pip install -r requirements.txt
```

```bash
export PIPELINE_USER_AGENT="Decorped puzzle pipeline you@example.com"
```

```bash
python -m puzzle_pipeline suggest --days 30
```

```bash
python -m puzzle_pipeline add 1
```

The [development guide](docs/development.md) explains each step and every option.
