"""Command line: `suggest` and `from-url` build suggestions; `list`, `add` and `drop` manage them."""
from __future__ import annotations

import argparse
import logging
import re
import sys
import time
from datetime import date, timedelta
from pathlib import Path
from typing import Iterable, NamedTuple

import requests

from puzzle_pipeline import classify, http
from puzzle_pipeline.build import Builder, Built, Skip
from puzzle_pipeline.checked import DEFAULT_CHECKED_FILE, Checked
from puzzle_pipeline.config import DEFAULT_BRANDS_FILE, DEFAULT_REPO_ROOT, PIPELINE_DIR, load_config
from puzzle_pipeline.content import Content, problems
from puzzle_pipeline.documents import Document, clean, html_to_paragraphs, plain
from puzzle_pipeline.sources import edgar, news, rss
from puzzle_pipeline.suggestions import DEFAULT_SUGGESTIONS_FILE, Suggestions, markdown

log = logging.getLogger("puzzle_pipeline")
SOURCES = ("edgar", "rss", "news")
DEFAULT_PROPOSED_FILE = PIPELINE_DIR / "proposed.txt"
STATEMENT_WORDS = 8  # quotes of one company starting with the same words are one statement
STORY_DAYS = 14  # one company's results with the same meaning this close together report one story


def ids(text: str) -> list[int]:
    """Suggestion ids from "3 5 8" or "3,5,8"."""
    try:
        return [int(part) for part in text.replace(",", " ").split()]
    except ValueError:
        raise argparse.ArgumentTypeError(f'"{text}" is not a list of suggestion ids') from None


# A pull request that turns suggestions into puzzles by hand names them on a line of its description,
# e.g. "Drops: 3, 5, 8"; the "Drop suggestions" workflow drops them once it is merged.
DROPS_LINE = re.compile(r"^\s*Drops:(.*)$", re.I | re.M)


def listed_drops(text: str) -> list[int]:
    """The suggestion ids on the "Drops:" lines of a pull request description, in order, each once."""
    found: list[int] = []
    for line in DROPS_LINE.findall(text):
        for part in line.replace(",", " ").split():
            if not part.isdigit():
                raise SystemExit(f'"Drops:" line: "{part}" is not a suggestion id')
            if int(part) not in found:
                found.append(int(part))
    return found


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="puzzle_pipeline", description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=DEFAULT_REPO_ROOT)
    parser.add_argument("--brands", type=Path, default=DEFAULT_BRANDS_FILE)
    parser.add_argument("--suggestions", type=Path, default=DEFAULT_SUGGESTIONS_FILE, help="the suggestion list")
    parser.add_argument(
        "--proposed", type=Path, default=DEFAULT_PROPOSED_FILE, help="source URLs suggested before (never again)"
    )
    parser.add_argument(
        "--checked",
        type=Path,
        default=DEFAULT_CHECKED_FILE,
        help="announcements earlier runs turned down (suggest skips them)",
    )
    parser.add_argument("--model", default=classify.DEFAULT_MODEL, help="zero-shot model on Hugging Face")
    parser.add_argument("--report", type=Path, help="also append the Markdown output to this file")
    parser.add_argument("--no-prettier", action="store_true", help="do not format the JSON files")
    parser.add_argument("-v", "--verbose", action="store_true")
    sub = parser.add_subparsers(dest="command", required=True)

    suggest = sub.add_parser("suggest", help="search recent announcements and add the best to the suggestions")
    suggest.add_argument("--days", type=int, default=7, help="search today and the N days before (default 7)")
    suggest.add_argument("--max-new", type=int, default=10, help="most suggestions to add (default 10)")
    suggest.add_argument("--sources", default=",".join(SOURCES), help="comma list of: edgar, rss, news")
    suggest.add_argument("--brand", action="append", help="only this brand (repeatable)")
    suggest.add_argument("--dry-run", action="store_true", help="print the suggestions, change no files")

    one = sub.add_parser("from-url", help="add one announcement to the suggestions")
    one.add_argument("url")
    one.add_argument("--brand", required=True, help="brand name, alias or ticker from brands.toml")
    one.add_argument("--date", default=date.today().isoformat(), help="announcement date, YYYY-MM-DD")
    one.add_argument("--title", help="source title (default: the page title)")
    one.add_argument("--news", action="store_true", help="news article: only use quoted text")
    one.add_argument("--dry-run", action="store_true", help="print the suggestion, change no files")

    sub.add_parser("list", help="show the suggestions waiting to be added")
    listed = sub.add_parser(
        "drop-listed", help='drop the suggestions on the "Drops:" lines of a pull request description'
    )
    listed.add_argument("description", type=Path, help="file with the pull request description")
    listed.add_argument(
        "--check", action="store_true", help="only check that every listed id is waiting; change nothing"
    )
    sub.add_parser(
        "companies", help="add every brand of brands.toml to content/companies.json, as companies players can guess"
    )

    add = sub.add_parser("add", help="append suggestions to content/puzzles.json, in the order given")
    add.add_argument("ids", type=ids, nargs="+", help='suggestion ids, e.g. "3 5 8"')
    add.add_argument("--verified", action="store_true", help="set verified: true (you checked them)")

    drop = sub.add_parser("drop", help="discard suggestions (they are never suggested again)")
    drop.add_argument("ids", type=ids, nargs="+", help='suggestion ids, e.g. "4 6"')
    return parser.parse_args(argv)


def add_companies(builder: Builder, config) -> str:
    """Adds every brand of `config` that content/companies.json lacks, so round 2 offers the players
    more companies than the puzzles' answers. The facts come from the same place as a puzzle's
    company: brands.toml where it gives them, else Wikidata and Wikipedia. A brand whose facts are
    incomplete or marked for review (`review` in brands.toml) is left out and listed. Returns the
    report as Markdown."""
    builder.prefetch_facts(config.brands)
    added, left_out = [], []
    for brand in config.brands:
        if brand.review and not builder.content.company_for(brand):
            left_out.append(f"- {brand.name}: {brand.review}")
            continue
        try:
            company, new = builder.company(brand, builder.facts(brand))
        except Skip as reason:
            left_out.append(f"- {reason}")
            continue
        if new:
            builder.content.add_company(company)
            added.append(f"- {company['name']} ({company['country']}, founded {company['founded']}, band {company['employeesBand']})")
    lines = [f"## Added {len(added)} companies to content/companies.json", "", *added, ""]
    if left_out:
        lines += [f"## Left out {len(left_out)} brands with facts to check", "", *left_out, ""]
    return "\n".join(lines)


def fetch_documents(args, config) -> list[Document]:
    """Every announcement of the chosen sources. The sources run at the same time; a URL found twice
    (two feeds of one brand) is read once."""
    brands = [config.brand(b) for b in args.brand] if args.brand else list(config.brands)
    end = date.today()
    start = end - timedelta(days=args.days)
    wanted = {s.strip() for s in args.sources.split(",") if s.strip()}
    if unknown := wanted - set(SOURCES):
        raise SystemExit(f"Unknown sources: {', '.join(sorted(unknown))}")
    settings = config.settings
    fetchers = {
        "edgar": lambda: edgar.fetch(brands, start, end),
        "rss": lambda: rss.fetch(brands, start, end),
        "news": lambda: news.fetch(brands, settings.news_domains, settings.news_queries, start, end),
    }

    def run(name: str) -> list[Document]:
        began = time.monotonic()
        # A source that fails as a whole (a refused request, a site that is down) is skipped,
        # so the other sources still produce suggestions.
        try:
            found = fetchers[name]()
        except requests.RequestException as error:
            log.error("Skipping source %s: %s", name, error)
            return []
        except Exception:  # a bug in one source must not stop the others
            log.exception("Skipping source %s after an error", name)
            return []
        log.info("Source %s: %d documents in %.0fs", name, len(found), time.monotonic() - began)
        return found

    documents: dict[str, Document] = {}
    for found in http.map_concurrently(run, [name for name in SOURCES if name in wanted]):
        for doc in found:
            documents.setdefault(doc.url, doc)
    return list(documents.values())


def url_document(args, config) -> Document:
    import trafilatura

    brand = config.brand(args.brand)
    html = http.get(args.url).text
    article = html_to_paragraphs(html)
    meta = trafilatura.extract_metadata(html)
    title = args.title or clean(meta.title if meta and meta.title else "") or args.url
    if args.news:
        return Document(brand, args.url, title, args.date, news.quoted_segments(article, brand), "news", "url", article)
    return Document(brand, args.url, title, args.date, article, "official", "url")


def build_all(
    builder: Builder,
    documents: list[Document],
    max_new: int,
    checked: Checked | None = None,
    waiting: Iterable[dict] = (),
    skip_repeats: bool = True,
) -> tuple[list[Built], list[str]]:
    """Builds every document that passes the cheap checks and keeps the `max_new` best, the most
    euphemistic first, and with `skip_repeats` none that repeats a statement or story of the
    `waiting` suggestions, of puzzles.json or of a better result. With `checked`, documents an earlier run turned down are skipped, and the ones this
    run turns down for good (`Skip.final`, repeats) are added to it."""
    built: list[Built] = []
    skipped: list[str] = []

    def skip(doc: Document, reason: str) -> None:
        skipped.append(f"{doc.brand.name}: {doc.url} ({reason})")
        log.info("Skip %s: %s", doc.url, reason)

    # First the checks without network or classifier, which rule out most announcements; then the
    # company facts of the brands still in, all at the same time; then the full build, one by one.
    began = time.monotonic()
    candidates = []
    earlier = 0
    for doc in documents:
        if checked is not None and (reason := checked.reason(doc.url)):
            skipped.append(f"{doc.brand.name}: {doc.url} ({reason}, in an earlier run)")
            earlier += 1
            continue
        try:
            builder.prepare(doc)
        except Skip as reason:
            skip(doc, str(reason))
            continue
        except Exception as error:  # a broken page must not stop the run
            skip(doc, f"error: {error}")
            log.exception("Error reading %s", doc.url)
            continue
        candidates.append(doc)
    log.info(
        "Quick checks: %d of %d announcements left in %.0fs (%d turned down in earlier runs)",
        len(candidates),
        len(documents),
        time.monotonic() - began,
        earlier,
    )
    began = time.monotonic()
    builder.prefetch_facts(doc.brand for doc in candidates)
    log.info("Company facts looked up in %.0fs", time.monotonic() - began)
    began = time.monotonic()
    for n, doc in enumerate(candidates, 1):
        log.info("Building %d/%d: %s %s", n, len(candidates), doc.brand.name, doc.url)
        try:
            result = builder.build(doc)
        except Skip as reason:
            skip(doc, str(reason))
            if checked is not None and reason.final:
                checked.add(doc.url, doc.date, str(reason))
            continue
        except Exception as error:  # a broken page must not stop the run
            skip(doc, f"error: {error}")
            log.exception("Error building %s", doc.url)
            continue
        built.append(result)
    log.info("Built %d of %d candidates in %.0fs", len(built), len(candidates), time.monotonic() - began)
    built.sort(key=lambda b: (len(b.notes), -b.score, -b.meaning.confidence))
    # Keep the best `max_new`, skipping repeats of a waiting suggestion, a puzzle or a better result:
    # two feeds can carry the same statement, a news article can quote a statement with a word
    # changed, and several outlets report the same news. Results with fewer warnings sort first, so
    # the company's own copy wins over a news article. Only kept results are reserved, so the rest can
    # be suggested by a later run.
    taken = [*(taken_suggestion(s) for s in waiting), *(taken_puzzle(p) for p in builder.content.puzzles)]
    kept: list[Built] = []
    for b in built:
        if len(kept) == max_new:
            break
        if builder.content.has_source(b.puzzle["sourceUrl"]) or builder.content.has_quote(b.puzzle["quote"]):
            continue
        result = Taken(b.company["id"], statement_key(b.puzzle["quote"]), b.meaning.label, b.puzzle["date"], "")
        if skip_repeats and (reason := repeats(result, taken)):
            skipped.append(f"{b.company['name']}: {b.puzzle['sourceUrl']} ({reason})")
            if checked is not None:
                checked.add(b.puzzle["sourceUrl"], b.puzzle["date"], reason)
            continue
        taken.append(Taken(*result[:4], "another result"))
        builder.content.reserve(b.puzzle["sourceUrl"], b.puzzle["quote"])
        kept.append(b)
    return kept, skipped


class Taken(NamedTuple):
    """A statement already suggested, in the game, or kept from this run: its company, `statement_key`,
    meaning and date, and how a skip reason names it."""

    company: str
    statement: str
    label: str
    day: str  # YYYY-MM-DD
    name: str


def taken_suggestion(s: dict) -> Taken:
    p = s["puzzle"]
    label = s["meaning"]["label"]
    return Taken(s["company"]["id"], statement_key(p["quote"]), label, p.get("date", ""), f"suggestion {s['id']}")


def taken_puzzle(p: dict) -> Taken:
    label = p["meaningOptions"][p["correctMeaning"]]
    return Taken(p["companyId"], statement_key(p["quote"]), label, p.get("date", ""), f"puzzle {p.get('number')}")


def repeats(result: Taken, taken: list[Taken]) -> str | None:
    """Why `result` repeats one of `taken`, or None: the same statement of the same company, or the
    same company and meaning within STORY_DAYS (one story reported twice)."""
    for t in taken:
        if t.company != result.company:
            continue
        if t.statement == result.statement:
            return f"same statement as {t.name}"
        if t.label == result.label and days_apart(t.day, result.day) <= STORY_DAYS:
            return f"same news as {t.name}"
    return None


def days_apart(a: str, b: str) -> int:
    try:
        return abs((date.fromisoformat(a) - date.fromisoformat(b)).days)
    except ValueError:  # a date missing or malformed: never the same story
        return STORY_DAYS + 1


def statement_key(quote: str) -> str:
    """The first words of a quote, lower-case and without punctuation: two quotes that start alike are
    the same statement."""
    return " ".join(plain(quote).split()[:STATEMENT_WORDS])


def skipped_markdown(skipped: list[str]) -> str:
    if not skipped:
        return ""
    lines = ["<details><summary>Announcements skipped</summary>", "", *(f"- {s}" for s in skipped[:200])]
    return "\n".join([*lines, "", "</details>", ""])


def output(args, text: str) -> None:
    print(text)
    if args.report:
        with args.report.open("a", encoding="utf-8") as f:
            f.write(text + "\n")


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    if args.command in ("add", "drop"):
        args.ids = [i for group in args.ids for i in group]
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO, format="%(levelname)s %(message)s")
    logging.getLogger("trafilatura").setLevel(logging.CRITICAL)  # noisy about odd HTML it still reads
    logging.getLogger("httpx").setLevel(logging.WARNING)  # logs every Hugging Face request
    content = Content(args.repo_root)
    content.load_proposed(args.proposed)
    suggestions = Suggestions(args.suggestions)
    for s in suggestions.items:
        content.reserve(s["puzzle"]["sourceUrl"], s["puzzle"]["quote"])

    if args.command in ("suggest", "from-url"):
        config = load_config(args.brands, args.repo_root)
        classifier = classify.ZeroShotClassifier(args.model)
        classifier.preload()  # loads the model while the pages download
        # from-url always builds its page: a person chose it, so an earlier verdict does not count.
        checked = Checked(args.checked) if args.command == "suggest" else None
        if args.command == "suggest":
            documents, max_new = fetch_documents(args, config), args.max_new
        else:
            documents, max_new = [url_document(args, config)], 1
        builder = Builder(content, classifier)
        # from-url builds the page a person chose, even when it repeats a story the list already has.
        chosen, skipped = build_all(
            builder, documents, max_new, checked, suggestions.items, skip_repeats=args.command == "suggest"
        )
        new = [suggestions.add(b, date.today()) for b in chosen]
        heading = f"{len(new)} new, {len(suggestions.items)} suggestion(s) waiting"
        new_ids = frozenset(s["id"] for s in new)
        output(args, markdown(suggestions.items, heading, new_ids) + skipped_markdown(skipped))
        if not args.dry_run:
            suggestions.save()
            content.save_proposed()
            if checked is not None:
                checked.save(date.today())
        log.info("Suggested %d, skipped %d announcement(s)", len(new), len(skipped))

    elif args.command == "companies":
        output(args, add_companies(Builder(content, classifier=None), load_config(args.brands, args.repo_root)))
        content.save(prettier=not args.no_prettier)

    elif args.command == "list":
        output(args, markdown(suggestions.items, "All suggestions waiting"))

    elif args.command == "add":
        added = []
        for s in suggestions.take(args.ids):
            company = content.company_for_id(s["company"]["id"]) or s["company"]
            if found := problems(s["puzzle"], company):
                raise SystemExit(f"Suggestion {s['id']}: {'; '.join(found)}")
            content.add_company(company)
            puzzle = content.add_puzzle({**s["puzzle"], "verified": bool(args.verified)})
            added.append(f"- Puzzle #{puzzle['number']} (suggestion {s['id']}, {company['name']}): {puzzle['quote']}")
        content.save(prettier=not args.no_prettier)
        suggestions.save()
        output(args, "\n".join([f"## Added {len(added)} puzzle(s) to content/puzzles.json", "", *added, ""]))

    elif args.command == "drop-listed":
        wanted = listed_drops(args.description.read_text(encoding="utf-8"))
        waiting = {s["id"] for s in suggestions.items}
        missing = [i for i in wanted if i not in waiting]
        if args.check:
            if missing:
                raise SystemExit(f"Not in the suggestion list: {', '.join(map(str, missing))}")
            output(args, f"Drops after merging: {', '.join(map(str, wanted)) or 'none'}.")
            return 0
        # After the merge an id may already be gone (dropped by hand meanwhile): drop the others.
        dropped = suggestions.take([i for i in wanted if i in waiting])
        if dropped:
            suggestions.save()
        gone = f" Already gone: {', '.join(map(str, missing))}." if missing else ""
        output(args, f"Dropped suggestion(s) {', '.join(str(s['id']) for s in dropped) or 'none'}.{gone}")

    elif args.command == "drop":
        dropped = suggestions.take(args.ids)
        suggestions.save()
        output(args, f"Dropped suggestion(s) {', '.join(str(s['id']) for s in dropped)}.")
    return 0
