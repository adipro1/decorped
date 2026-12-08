# Using the puzzle pipeline

This guide is for whoever fills the game with puzzles. It needs no programming: everything happens
in the browser, on the repository's GitHub page. The [setup guide](setup.md) must be done once
before the first run.

## The idea in one paragraph

The game shows one puzzle a day: puzzle N of `content/puzzles.json` on day N, starting with puzzle 1
on 10 December 2026. When the file runs out, the game starts again at puzzle 1. The pipeline helps
you grow that file. It reads recent announcements from well-known companies, finds sentences written
in corporate euphemism, and turns each one into a complete puzzle. It does not add these puzzles to
the game: it keeps them in a **suggestion list**, and you choose which ones go into the game.

## Step 1: get suggestions

1. Open the repository on GitHub and click the **Actions** tab.
2. In the list on the left, click **Suggest puzzles**.
3. Click **Run workflow** (top right of the run list). A small form opens:

   | Field                | What to enter                                                                                                                                                                                                                                                                                                                                                                            |
   | -------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
   | Search today and …   | How many days back to look. The default, 7, suits a weekly run; use 30 for a first run.                                                                                                                                                                                                                                                                                                  |
   | Most new suggestions | The most suggestions this run adds (default 10).                                                                                                                                                                                                                                                                                                                                         |
   | Sources              | The default is `edgar,rss`. `edgar` = press releases filed with the SEC, `rss` = company newsrooms, `news` = news articles quoting a company. Add `news` for more candidates; it makes a run take up to 50 minutes instead of about 5, because GDELT allows one search every 5.5 seconds and often drops connections from GitHub's runners. See [how it works](how-it-works.md#1-fetch). |
   | Only these brands    | Leave empty for every brand in `brands.toml`, or type names separated by commas, e.g. `Nike, Spotify`.                                                                                                                                                                                                                                                                                   |

4. Click the green **Run workflow** button. After a few seconds a new run appears in the list; click
   it. A run takes about 5–20 minutes, depending on how many days and brands it searches.
5. When the run shows a green tick, scroll down its page to the **summary**. It lists every
   suggestion that is waiting, newest marked "(new)". Each suggestion shows:
   - its **id** and company, e.g. "4. Ford";
   - the **quote**, copied word for word from the source;
   - the **source**: a link to the original announcement and its date;
   - the four **options**, with the answer in bold, and how confident the classifier was;
   - the one-sentence **explanation** shown on the end screen;
   - the **euphemisms** that made the pipeline pick this sentence;
   - for a company new to the game, its **facts** (country, founding year, size) and where they came
     from;
   - **⚠️ warnings**, such as low classifier confidence or a quote taken from a news article.

   At the bottom, a folded list ("Announcements skipped") shows every announcement the run looked at
   and why it did not become a suggestion. Most are skipped because they contain no euphemism.

Few company announcements are bad news, so a run often finds only a handful of suggestions, and
sometimes none. Searching more days or running again a week later finds more.

## Step 2: choose

Open the links of the suggestions you like and read the source around the quote. A good suggestion:

- is funny or interesting to decode, and from a brand teenagers know;
- has the right answer in bold (the classifier gets some wrong, especially with a ⚠️ warning);
- is not about deaths, accidents, violence or other tragedies (the pipeline filters these, but
  check anyway).

Note the ids of the ones you want, in the order you want them played, e.g. `7 3 9`. Note the ids of
the ones you never want to see again, too.

## Step 3: add them to the game

1. In the **Actions** tab, click **Add puzzles**, then **Run workflow**.
2. Fill in the form:

   | Field                           | What to enter                                                                                                                                                                                                             |
   | ------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
   | Suggestion ids to add, in order | The ids you chose, separated by spaces or commas: `7 3 9`. They are added in this order.                                                                                                                                  |
   | Suggestion ids to discard       | Ids you do not want. They leave the list and are never suggested again. Leave empty to keep everything else waiting.                                                                                                      |
   | I checked the added puzzles …   | Tick this only if you already compared each quote with its source using the checklist in the [content guide](../../../content/CONTENT_GUIDE.md#checklist-before-setting-verified-true). It marks the puzzles as verified. |

3. Click **Run workflow**. The run takes about two minutes. It appends the chosen puzzles to the end
   of `content/puzzles.json`, adds any new company to `content/companies.json`, checks that both
   files are valid, and opens a pull request called "Content: add puzzles from suggestions …". The
   run's summary shows the puzzle number each suggestion became.

To see the waiting suggestions again without searching, run **Add puzzles** with both id fields
empty: the run's summary lists them.

## Step 4: review and merge

Open the pull request (the **Pull requests** tab). Its "Files changed" view shows the new puzzles
in `content/puzzles.json`. Before merging:

1. Go through the checklist in the [content guide](../../../content/CONTENT_GUIDE.md#checklist-before-setting-verified-true)
   for each puzzle. The parts the pipeline fills in automatically need the closest look:
   - **reveal steps**: they must not give the company away; look for a product, a person (a CEO's
     name) or a place the masking missed;
   - **answer options and explanation**: the classifier picked them; fix the answer or the wording
     if needed;
   - **company facts**: the employee count can be years old.
2. Fix anything wrong by editing the file in the pull request (the pencil icon in "Files changed",
   or on your computer). Set `"verified": true` on each puzzle you checked.
3. Merge the pull request. The puzzles go live on the website after the next deploy; the game plays
   them on the days matching their numbers. While any puzzle still has `"verified": false`, the site
   shows a "demo content" banner and `npm run build` (the production build) fails, so set
   `verified: true` once you have checked each one.

If you decide against a puzzle after adding it, delete it from `content/puzzles.json` in the pull
request and renumber the puzzles after it (`npm run validate` checks the numbering). A suggestion
that was added is no longer in the list, so the pipeline does not offer it again.

## Adding your own find

When you find a good announcement yourself, a developer can turn it into a suggestion with one
command (see the [developer guide](development.md#build-one-puzzle-from-a-link)):

```bash
python -m puzzle_pipeline from-url https://example.com/press-release --brand Nike
```

## When something goes wrong

See [troubleshooting](troubleshooting.md).
