# Setting up the puzzle pipeline

The two workflows, **Suggest puzzles** and **Add puzzles**, need a few repository settings. Changing
them needs admin access to the repository. They only matter once the workflow files are on `main`:
GitHub lists a workflow in the Actions tab only after it is merged.

| Setting                                                                  | Needed for                                  | Without it                                                                       |
| ------------------------------------------------------------------------ | ------------------------------------------- | -------------------------------------------------------------------------------- |
| [`PIPELINE_USER_AGENT` variable](#1-a-contact-for-the-sec)               | SEC filings in "Suggest puzzles"            | "Suggest puzzles" skips SEC filings and uses only newsrooms and news.            |
| [Workflows may open pull requests](#2-let-workflows-open-pull-requests)  | "Add puzzles"                               | "Add puzzles" fails at the step that opens the pull request.                     |
| [`PIPELINE_TOKEN` secret](#3-optional-a-token-that-starts-ci) (optional) | The CI check on "Add puzzles" pull requests | CI never starts on those pull requests (the workflow checks the content itself). |

## 1. A contact for the SEC

### What the SEC is

The SEC (U.S. Securities and Exchange Commission) is the US government agency that oversees the stock
market. Every company listed on a US stock exchange must file public reports with it, and the SEC
publishes them for free in a database called **EDGAR**. One report type, **Form 8-K**, must be filed
within days of any important event: layoffs, a restructuring, a boss leaving, a factory closing. The
company's press release is usually attached to it. Foreign companies listed in the US (such as Sony
or Spotify) file the similar **Form 6-K**, often with the whole announcement in the form itself. These
press releases are official company statements, often in exactly the language the game decodes, so
EDGAR is the pipeline's best source. The pipeline reads every 8-K and 6-K that the watched companies
filed in the searched days, at no more than ten requests per second, the SEC's limit.

### Why it needs a contact, not a key

EDGAR needs no account, key or token. Its one rule for programs is that every request names who
sends it, with an email address, so the SEC can reach the owner of a program that sends too many
requests. The pipeline sends the value of `PIPELINE_USER_AGENT` with each request to the SEC for
that purpose, and to no other site: every other site gets only the name "Decorped puzzle pipeline"
and the repository URL. Without an email address in the value, the SEC refuses the requests, so the
pipeline skips EDGAR.

Any address that someone reads works; it need not be personal. A separate address or an alias for
the project keeps a private inbox out of it. The SEC writes only when a program sends too many
requests, which the pipeline's pacing prevents.

### Steps

1. On the repository page: **Settings → Secrets and variables → Actions**.
2. Open the **Variables** tab and click **New repository variable**.
3. Name: `PIPELINE_USER_AGENT`. Value: a short name and a working email address, for example
   `Decorped puzzle pipeline your-name@example.com`. Leave out web addresses: the SEC refuses
   every request whose User-Agent contains a URL, even one without `https://`.
4. Click **Add variable**.

Use a variable, not a secret: the value is not sensitive, and a variable stays readable for
whoever maintains the repository.

## 2. Let workflows open pull requests

"Add puzzles" opens a pull request with the chosen puzzles. GitHub blocks that by default.

1. On the repository page: **Settings → Actions → General**.
2. Under **Workflow permissions**, tick **Allow GitHub Actions to create and approve pull requests**.
3. Click **Save**.

"Suggest puzzles" does not need this setting: it stores the suggestion list on its own branch and
opens no pull request.

## 3. Optional: a token that starts CI

When a workflow opens a pull request with GitHub's built-in token, GitHub does not start any other
workflow for it, so the **CI** check never runs on "Add puzzles" pull requests. "Add puzzles"
already runs the content checks itself before it opens the pull request (`prettier --check`,
`npm run validate` and the content test), but if the `main` branch requires the CI check, the pull
request cannot be merged without it.

A personal access token avoids this, because GitHub treats a pull request opened with it like one
opened by its owner.

1. On GitHub: **your profile picture → Settings → Developer settings → Personal access tokens →
   Fine-grained tokens → Generate new token**.
2. Name it, for example `decorped puzzle pipeline`, and choose an expiry date.
3. **Repository access**: "Only select repositories" → `adipro1/decorped`.
4. **Permissions → Repository permissions**: **Contents**: Read and write; **Pull requests**: Read and
   write.
5. Click **Generate token** and copy it.
6. On the repository page: **Settings → Secrets and variables → Actions → Secrets** tab → **New
   repository secret**. Name: `PIPELINE_TOKEN`; paste the token; **Add secret**.

Pull requests the workflow opens then appear under the token owner's account. When the token
expires, "Add puzzles" fails at its first step (checkout); replace the secret with a new token, or
delete the secret to go back to the built-in token.

## Checking the setup

1. Run **Suggest puzzles** with "Search today and …" set to `30`. In the run's log, the step "Find
   suggestions" prints `EDGAR: N documents from N filings of N companies`. A line "Skipping EDGAR: the
   SEC requires a contact email" means setting 1 is missing.
2. Run **Add puzzles** with one suggestion id from that run. A pull request appears. If the step
   "Open the pull request" fails with an error that GitHub Actions is not permitted to create pull
   requests, setting 2 is missing.
3. On that pull request, the **Checks** tab shows CI running only if setting 3 is in place.

## Where the suggestion list is kept

Both workflows keep the suggestion list on a branch called `puzzle-suggestions`, which "Suggest
puzzles" creates on its first run. It holds two data files and a short README, and every run
replaces its single commit. Do not merge it, delete it or edit it by hand: deleting it empties the
suggestion list and lets the pipeline suggest old announcements again. See
[how it works](how-it-works.md#the-suggestion-list) for its format.
