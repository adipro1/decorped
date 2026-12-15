# Using the puzzle pipeline

This guide is for whoever fills the game with puzzles. Finding and dropping suggestions happens in
the browser, on the repository's GitHub page; adding puzzles happens in a pull request made on a
computer with the project checked out (or by Claude Code). The [setup guide](setup.md) must be done
once before the first run.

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

   | Field                | What to enter                                                                                                                                                                                                                               |
   | -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
   | Search today and …   | How many days back to look. The default, 7, suits a weekly run; use 30 for a first run.                                                                                                                                                     |
   | Most new suggestions | The most suggestions this run adds (default 10).                                                                                                                                                                                            |
   | Sources              | The default is `edgar,rss,news`: `edgar` = press releases and announcements filed with the SEC, `rss` = company newsrooms, `news` = news articles quoting a company. Leave one out to skip it. See [how it works](how-it-works.md#1-fetch). |
   | Only these brands    | Leave empty for every brand in `brands.toml`, or type names separated by commas, e.g. `Nike, Spotify`.                                                                                                                                      |

4. Click the green **Run workflow** button. After a few seconds a new run appears in the list; click
   it. A run takes about 5–15 minutes, depending on how many days and brands it searches.
5. When the run shows a green tick, scroll down its page to the **summary**. It lists every
   suggestion that is waiting, newest marked "(new)". Each suggestion shows:
   - its **id** and company, e.g. "4. Ford";
   - the **quote**, copied word for word from the source;
   - the **source**: a link to the original announcement and its date;
   - the four **options**, with the answer in bold, and how confident the classifier was;
   - the one-sentence **explanation** shown on the end screen;
   - the **euphemisms** that made the pipeline pick this sentence, and the meanings the headline or
     text **states** plainly, which the answer was chosen from;
   - for a company new to the game, its **facts** (country, founding year, size) and where they came
     from;
   - **⚠️ warnings**, such as a quote taken from a news article, reveal steps taken from the
     article around it, or a quote that is part of a longer statement.

   At the bottom, a folded list ("Announcements skipped") shows every announcement the run looked at
   and why it did not become a suggestion. Most are skipped because they contain no euphemism. An
   announcement an earlier run turned down is not read again; its reason ends with "in an earlier
   run".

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

## Step 3: add them in a pull request

Puzzles are always added by hand, so each one can be fixed before it goes in. On your computer, in
the project folder (or ask Claude Code to do these steps):

1. Get the waiting suggestions and create a branch:

   ```bash
   tools/puzzle-pipeline/state.sh get
   ```

2. Append the chosen suggestions to `content/puzzles.json`, in the order given, with their companies
   (from `tools/puzzle-pipeline/`, see the [developer guide](development.md#manage-the-list)):

   ```bash
   python -m puzzle_pipeline add 7 3 9
   ```

3. Fix what the checklist below finds, then run `npm run check`.
4. Open a pull request. Put a line in its description that lists the suggestions it uses, and any
   you want to discard as well:

   ```text
   Drops: 7, 3, 9
   ```

The **Drop suggestions** check on the pull request confirms that every listed id is waiting. When
the pull request is merged, the same workflow drops them from the list, so they are not suggested
again. `add` itself changes only your local copy of the list.

To discard suggestions without a pull request, run **Drop suggestions** from the **Actions** tab
with their ids. Run it with the field empty to list the waiting suggestions and their ids.

## Step 4: review and merge

Before merging the pull request:

1. Go through the checklist in the [content guide](../../../content/CONTENT_GUIDE.md#checklist-before-setting-verified-true)
   for each puzzle. The parts the pipeline fills in automatically need the closest look:
   - **reveal steps**: they must not give the company away; look for a product, a person (a CEO's
     name) or a place the masking missed;
   - **answer options and explanation**: the classifier picked them; fix the answer or the wording
     if needed;
   - **company facts**: the employee count can be years old.
2. Set `"verified": true` on each puzzle you checked.
3. Merge the pull request. The puzzles go live on the website after the next deploy; the game plays
   them on the days matching their numbers. Unverified puzzles appear only on the preview
   (https://decorped.com/preview/), so you can play them there first; the public site shows puzzles
   up to the first one that isn't verified, so set `verified: true` once you have checked each one.

If you decide against a puzzle after adding it, delete it from `content/puzzles.json` in the pull
request and renumber the puzzles after it (`npm run validate` checks the numbering). Keep its id on
the "Drops:" line if it should never be suggested again; remove the id to leave it waiting.

## Adding your own find

When you find a good announcement yourself, a developer can turn it into a suggestion with one
command (see the [developer guide](development.md#build-one-puzzle-from-a-link)):

```bash
python -m puzzle_pipeline from-url https://example.com/press-release --brand Nike
```

## When something goes wrong

See [troubleshooting](troubleshooting.md).
