# Setting up the puzzle pipeline

The two workflows, **Suggest puzzles** and **Drop suggestions**, need one repository setting.
Changing it needs admin access to the repository. They only matter once the workflow files are on `main`:
GitHub lists a workflow in the Actions tab only after it is merged.

| Setting                                                    | Needed for                       | Without it                                                            |
| ---------------------------------------------------------- | -------------------------------- | --------------------------------------------------------------------- |
| [`PIPELINE_USER_AGENT` variable](#1-a-contact-for-the-sec) | SEC filings in "Suggest puzzles" | "Suggest puzzles" skips SEC filings and uses only newsrooms and news. |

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

## Checking the setup

1. Run **Suggest puzzles** with "Search today and …" set to `30`. In the run's log, the step "Find
   suggestions" prints `EDGAR: N documents from N filings of N companies`. A line "Skipping EDGAR: the
   SEC requires a contact email" means setting 1 is missing.
2. Run **Drop suggestions** with the field empty. Its summary lists the waiting suggestions.

## Where the suggestion list is kept

Both workflows keep the suggestion list on a branch called `puzzle-suggestions`, which "Suggest
puzzles" creates on its first run. It holds two data files and a short README, and every run
replaces its single commit. Do not merge it, delete it or edit it by hand: deleting it empties the
suggestion list and lets the pipeline suggest old announcements again. See
[how it works](how-it-works.md#the-suggestion-list) for its format.
