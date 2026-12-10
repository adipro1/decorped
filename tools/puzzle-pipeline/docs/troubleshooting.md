# Troubleshooting the puzzle pipeline

Each problem below names where it shows up, its cause and the fix. In a workflow run, click the
failed step in the run's log to see its output.

## "Suggest puzzles" found no suggestions

The summary's folded list "Announcements skipped" names each announcement the run read and why it
was skipped.

- **"no euphemistic sentence"** for most of them: normal. Most company news is product launches and
  good news. Search more days (`30`), or run again a week later. When an announcement about bad news
  has a sentence you would have picked, add its softening phrases to `LEXICON`
  ([development](development.md#changing-what-it-looks-for)).
- **"…, in an earlier run"**: an earlier run turned the announcement down for that reason, and this
  run did not read it again (`checked.json`, [details](how-it-works.md#the-suggestion-list)).
- **The list is empty**: the run read no announcements. Check the log of "Find suggestions" for the
  lines `EDGAR: N documents from N filings`, `RSS: N newsroom posts`, `News: N articles` and
  `Source …: N documents`, and the warnings near them.
- **"not bad news"**: the classifier rated the text as good news or a routine update.
- **"possible tragedy"**: the announcement mentions a death, an accident, violence or a disaster.
  This filter is deliberate. A business or software phrase that uses such a word figuratively ("a
  bidding war", "the app crashed") does not count; when another one causes a wrong skip, add it to
  `FIGURATIVE` in `classify.py`.
- **"already used or proposed"**: the announcement was suggested before. A suggestion you dropped
  never comes back, though the same news from another outlet can, once no waiting suggestion or
  puzzle covers it.
- **"Wikidata has no employeesBand"** (or country, founded): the company's facts are missing on
  Wikidata and Wikipedia. Check the fact in a reliable source and add it to the brand in
  `brands.toml` (`employeesBand = 3`, `country = "US"`, `founded = 2004`).
- **"the Wikidata lookup failed"**: Wikidata did not answer in time. The facts may well exist; the
  next run asks again. A run never records this reason, so nothing is lost.
- **"same statement as another result"** (or as suggestion N, or puzzle N): two sources carry the
  same statement, for example the company's newsroom and a news article quoting it with a word
  changed. Within one run the pipeline keeps the company's own copy.
- **"same news as another result"** (or as suggestion N, or puzzle N): the result has the same
  company and meaning as another one dated within 14 days, usually the same news reported by
  several outlets. Within one run the pipeline keeps the one with the fewest warnings.
- **"unclear meaning"**: the classifier could not tell which meaning the announcement has. Most
  such announcements are not about bad news at all. An SEC filing needs a more certain answer (0.6)
  than other announcements (0.3).

## "Skipping EDGAR: the SEC requires a contact email"

The repository variable `PIPELINE_USER_AGENT` is missing or has no email address in it. See
[setup](setup.md#1-a-contact-for-the-sec). Locally, export the variable before running.

## "Skipping source edgar: 403 Client Error: Forbidden"

The SEC refused the request because of the value of `PIPELINE_USER_AGENT`. The SEC accepts only a
name and an email address, such as `Decorped puzzle pipeline your-name@example.com`, and refuses a
value that contains a web address. Edit the variable under **Settings → Secrets and variables →
Actions → Variables**. The run still finishes with suggestions from the other sources.

## "No SEC CIK for ticker …"

The SEC's ticker list no longer has that ticker, usually because the company was bought, merged or
delisted. Remove `ticker` from that brand in `brands.toml`; its newsroom feeds and news still work.

## "News search … failed"

Bing News refused or dropped one search. The other searches still run. When every news search fails
on a run, Bing is refusing requests from GitHub's runners for a while; run again later, or leave
`news` out of the sources for now.

## "… failed N requests: skipped for the rest of this run"

A site timed out or dropped the connection at least three times, and at least as often as it
answered, so the pipeline stopped asking it for the rest of the run. Without this, one site that hangs
would hold up the run for a long time. A site that answers most requests and only sometimes times
out stays in use; its failed pages show up as "Could not fetch …". Nothing needs fixing unless the
same site is skipped on every run: then check its feed (below).

## "Feed … failed" or "Could not fetch …"

A newsroom changed or removed its feed, or a page refused the request. One failure is harmless. If a
feed fails on every run, open its URL in a browser; when it no longer returns RSS, remove it from
`brands.toml` or replace it.

## "Add puzzles" fails

| Message in the log                                          | Cause and fix                                                                                                                                                                                                       |
| ----------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `No suggestion with id 7`                                   | The id is not in the list: it was added or dropped before, or it is a typo. Run "Add puzzles" with both id fields empty to see the current ids.                                                                     |
| `Each suggestion id may appear only once`                   | The same id is in the "add" field twice.                                                                                                                                                                            |
| `Suggestion 7: quote names the company (…)`                 | The company's name now appears in the quote, usually because someone added an alias to `companies.json`. Drop the suggestion.                                                                                       |
| `npm run validate` errors in "Check the content"            | `content/puzzles.json` breaks a content rule, for example a duplicate quote. The run stops before opening the pull request and leaves the suggestion list unchanged; fix the file on `main` or drop the suggestion. |
| "GitHub Actions is not permitted to create … pull requests" | [Setup step 2](setup.md#2-let-workflows-open-pull-requests) is missing.                                                                                                                                             |
| Checkout fails with a credentials error                     | The `PIPELINE_TOKEN` secret holds an expired token. Replace it or delete the secret ([setup step 3](setup.md#3-optional-a-token-that-starts-ci)).                                                                   |

A failed "Add puzzles" run saves nothing, so rerunning it with the same ids is safe.

## The CI check does not run on an "Add puzzles" pull request

GitHub does not start other workflows on a pull request that a workflow opened with its built-in
token. Add the `PIPELINE_TOKEN` secret ([setup step 3](setup.md#3-optional-a-token-that-starts-ci)).
For a single pull request, closing and reopening it from your own account also starts CI.

## A puzzle is wrong

Fix it in the pull request before merging, or on `main` afterwards:

- **Wrong answer**: change `correctMeaning` (0–3) or the texts in `meaningOptions`, and
  `meaningExplained`.
- **A reveal step gives the company away**: replace the name with `[COMPANY]` or `[PRODUCT]`, or
  delete that step. These two replacements are the only changes the content guide allows.
- **Wrong company fact**: fix it in `content/companies.json`; it applies to every puzzle of that
  company.
- **The quote is cut badly**: copy a better one or two sentences from the source word for word, or
  delete the puzzle and renumber the ones after it.

## The suggestion list is gone

The list lives on the branch `puzzle-suggestions`. If someone deleted that branch, the next
"Suggest puzzles" run starts an empty list, and it may suggest again announcements that were
dropped before. Drop those again with "Add puzzles"; they are then remembered as before.
