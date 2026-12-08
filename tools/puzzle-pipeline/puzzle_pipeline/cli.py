"""Command line: `suggest` and `from-url` build suggestions; `list`, `add` and `drop` manage them."""
from __future__ import annotations

import argparse
import logging
import sys
from datetime import date, timedelta
from pathlib import Path

import requests

from puzzle_pipeline import classify, http
from puzzle_pipeline.build import Builder, Built, Skip
from puzzle_pipeline.config import DEFAULT_BRANDS_FILE, DEFAULT_REPO_ROOT, PIPELINE_DIR, load_config
from puzzle_pipeline.content import Content, problems
from puzzle_pipeline.documents import Document, clean, html_to_paragraphs
from puzzle_pipeline.sources import edgar, news, rss
from puzzle_pipeline.suggestions import DEFAULT_SUGGESTIONS_FILE, Suggestions, markdown

log = logging.getLogger("puzzle_pipeline")
SOURCES = ("edgar", "rss", "news")
DEFAULT_PROPOSED_FILE = PIPELINE_DIR / "proposed.txt"


def ids(text: str) -> list[int]:
    """Suggestion ids from "3 5 8" or "3,5,8"."""
    try:
        return [int(part) for part in text.replace(",", " ").split()]
    except ValueError:
        raise argparse.ArgumentTypeError(f'"{text}" is not a list of suggestion ids') from None


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="puzzle_pipeline", description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=DEFAULT_REPO_ROOT)
    parser.add_argument("--brands", type=Path, default=DEFAULT_BRANDS_FILE)
    parser.add_argument("--suggestions", type=Path, default=DEFAULT_SUGGESTIONS_FILE, help="the suggestion list")
    parser.add_argument(
        "--proposed", type=Path, default=DEFAULT_PROPOSED_FILE, help="source URLs suggested before (never again)"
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

    add = sub.add_parser("add", help="append suggestions to content/puzzles.json, in the order given")
    add.add_argument("ids", type=ids, nargs="+", help='suggestion ids, e.g. "3 5 8"')
    add.add_argument("--verified", action="store_true", help="set verified: true (you checked them)")

    drop = sub.add_parser("drop", help="discard suggestions (they are never suggested again)")
    drop.add_argument("ids", type=ids, nargs="+", help='suggestion ids, e.g. "4 6"')
    return parser.parse_args(argv)


def fetch_documents(args, config) -> list[Document]:
    brands = [config.brand(b) for b in args.brand] if args.brand else list(config.brands)
    end = date.today()
    start = end - timedelta(days=args.days)
    wanted = {s.strip() for s in args.sources.split(",") if s.strip()}
    if unknown := wanted - set(SOURCES):
        raise SystemExit(f"Unknown sources: {', '.join(sorted(unknown))}")
    fetchers = {
        "edgar": lambda: edgar.fetch(brands, list(config.settings.edgar_phrases), start, end),
        "rss": lambda: rss.fetch(brands, start, end),
        "news": lambda: news.fetch(brands, config.settings.news_domains, start, end),
    }
    documents: list[Document] = []
    for name in SOURCES:
        if name not in wanted:
            continue
        # A source that fails as a whole (a refused request, a site that is down) is skipped,
        # so the other sources still produce suggestions.
        try:
            documents += fetchers[name]()
        except requests.RequestException as error:
            log.error("Skipping source %s: %s", name, error)
    return documents


def url_document(args, config) -> Document:
    import trafilatura

    brand = config.brand(args.brand)
    html = http.get(args.url).text
    paragraphs = html_to_paragraphs(html)
    if args.news:
        paragraphs = news.quoted_segments(paragraphs, brand)
    meta = trafilatura.extract_metadata(html)
    title = args.title or clean(meta.title if meta and meta.title else "") or args.url
    kind = "news" if args.news else "official"
    return Document(brand, args.url, title, args.date, paragraphs, kind, "url")


def build_all(builder: Builder, documents: list[Document], max_new: int) -> tuple[list[Built], list[str]]:
    """Builds every document and keeps the `max_new` best, the most euphemistic first."""
    built: list[Built] = []
    skipped: list[str] = []
    for doc in documents:
        try:
            result = builder.build(doc)
        except Skip as reason:
            skipped.append(f"{doc.brand.name}: {doc.url} ({reason})")
            log.info("Skip %s: %s", doc.url, reason)
            continue
        except Exception as error:  # a broken page must not stop the run
            skipped.append(f"{doc.brand.name}: {doc.url} (error: {error})")
            log.exception("Error building %s", doc.url)
            continue
        built.append(result)
    built.sort(key=lambda b: (b.notes != [], -b.score, -b.meaning.confidence))
    # Keep the best `max_new`, skipping repeats (two feeds can carry the same statement). Only kept
    # results are reserved, so the rest can be suggested by a later run.
    kept: list[Built] = []
    for b in built:
        if len(kept) == max_new:
            break
        if builder.content.has_source(b.puzzle["sourceUrl"]) or builder.content.has_quote(b.puzzle["quote"]):
            continue
        builder.content.reserve(b.puzzle["sourceUrl"], b.puzzle["quote"])
        kept.append(b)
    return kept, skipped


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
        if args.command == "suggest":
            documents, max_new = fetch_documents(args, config), args.max_new
        else:
            documents, max_new = [url_document(args, config)], 1
        builder = Builder(content, classify.ZeroShotClassifier(args.model))
        chosen, skipped = build_all(builder, documents, max_new)
        new = [suggestions.add(b, date.today()) for b in chosen]
        heading = f"{len(new)} new, {len(suggestions.items)} suggestion(s) waiting"
        new_ids = frozenset(s["id"] for s in new)
        output(args, markdown(suggestions.items, heading, new_ids) + skipped_markdown(skipped))
        if not args.dry_run:
            suggestions.save()
            content.save_proposed()
        log.info("Suggested %d, skipped %d announcement(s)", len(new), len(skipped))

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

    elif args.command == "drop":
        dropped = suggestions.take(args.ids)
        suggestions.save()
        output(args, f"Dropped suggestion(s) {', '.join(str(s['id']) for s in dropped)}.")
    return 0
