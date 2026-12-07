"""Command line: `python -m puzzle_pipeline run` (daily search) and `from-url` (one announcement)."""
from __future__ import annotations

import argparse
import logging
import sys
from datetime import date, timedelta
from pathlib import Path

from puzzle_pipeline import classify, http
from puzzle_pipeline.build import Builder, Built, Skip
from puzzle_pipeline.config import DEFAULT_BRANDS_FILE, DEFAULT_REPO_ROOT, load_config
from puzzle_pipeline.content import Content
from puzzle_pipeline.documents import Document, clean, html_to_paragraphs
from puzzle_pipeline.sources import edgar, news, rss

log = logging.getLogger("puzzle_pipeline")
SOURCES = ("edgar", "rss", "news")

CHECKLIST = """\
## Review checklist (per puzzle)

Every puzzle here has `verified: false`. Before setting `verified: true`, go through the checklist in
[content/CONTENT_GUIDE.md](content/CONTENT_GUIDE.md#checklist-before-setting-verified-true), in particular:

- [ ] The quote matches the source character for character, and the cut does not change its meaning.
- [ ] The reveal steps give nothing away (look for product, person and place names the masking missed).
- [ ] The correct meaning is right, and `meaningExplained` is true and supported by the source.
- [ ] The company facts are right (Wikidata can be out of date).
- [ ] The announcement is not about deaths, accidents, violence or other tragedies.

Delete a puzzle you do not want, then renumber the ones after it; `npm run validate` checks the
numbering. The next pipeline run keeps your edits and does not propose a deleted puzzle again.
"""


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="puzzle_pipeline", description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=DEFAULT_REPO_ROOT)
    parser.add_argument("--brands", type=Path, default=DEFAULT_BRANDS_FILE)
    parser.add_argument("--model", default=classify.DEFAULT_MODEL, help="zero-shot model on Hugging Face")
    parser.add_argument("--report", type=Path, help="write a Markdown report (the pull-request body)")
    parser.add_argument("--dry-run", action="store_true", help="print the puzzles, change no files")
    parser.add_argument("--no-prettier", action="store_true", help="do not format the JSON files")
    parser.add_argument(
        "--proposed", type=Path, help="file of source URLs proposed before; skipped, and updated on save"
    )
    parser.add_argument("-v", "--verbose", action="store_true")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="search the last days' announcements and add the best puzzles")
    run.add_argument("--days", type=int, default=2, help="how many days back to search (default 2)")
    run.add_argument("--max-new", type=int, default=3, help="most puzzles to add per run (default 3)")
    run.add_argument("--sources", default=",".join(SOURCES), help="comma list of: edgar, rss, news")
    run.add_argument("--brand", action="append", help="only this brand (repeatable)")
    run.add_argument("--carry-puzzles", type=Path, help="puzzles.json of the earlier pipeline branch")
    run.add_argument("--carry-companies", type=Path, help="companies.json of the earlier pipeline branch")

    one = sub.add_parser("from-url", help="build a puzzle from one announcement")
    one.add_argument("url")
    one.add_argument("--brand", required=True, help="brand name, alias or ticker from brands.toml")
    one.add_argument("--date", default=date.today().isoformat(), help="announcement date, YYYY-MM-DD")
    one.add_argument("--title", help="source title (default: the page title)")
    one.add_argument("--news", action="store_true", help="news article: only use quoted text")
    return parser.parse_args(argv)


def fetch_documents(args, config) -> list[Document]:
    brands = [config.brand(b) for b in args.brand] if args.brand else list(config.brands)
    end = date.today()
    start = end - timedelta(days=args.days)
    wanted = {s.strip() for s in args.sources.split(",") if s.strip()}
    if unknown := wanted - set(SOURCES):
        raise SystemExit(f"Unknown sources: {', '.join(sorted(unknown))}")
    documents: list[Document] = []
    if "edgar" in wanted:
        documents += edgar.fetch(brands, list(config.settings.edgar_phrases), start, end)
    if "rss" in wanted:
        documents += rss.fetch(brands, start, end)
    if "news" in wanted:
        documents += news.fetch(brands, config.settings.news_domains, start, end)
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
    """Builds every document, then keeps the best `max_new`, at most one per company."""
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
    chosen, companies = [], set()
    for b in built:
        if len(chosen) < max_new and b.company["id"] not in companies:
            chosen.append(b)
            companies.add(b.company["id"])
    return chosen, skipped


def report(added: list[tuple[dict, Built]], carried: list[dict], skipped: list[str]) -> str:
    lines = ["Automated puzzle candidates from the puzzle pipeline (`tools/puzzle-pipeline`).", ""]
    for puzzle in carried:
        lines += [
            f"### Puzzle #{puzzle['number']}: `{puzzle['companyId']}` (from an earlier run)",
            "",
            f"> {puzzle['quote']}",
            "",
            f"- Source: [{puzzle['sourceTitle']}]({puzzle['sourceUrl']}) ({puzzle['date']})",
            "",
        ]
    for puzzle, b in added:
        scores = sorted(b.meaning.scores.items(), key=lambda kv: kv[1], reverse=True)[:4]
        lines += [
            f"### Puzzle #{puzzle['number']}: {b.company['name']}",
            "",
            f"> {puzzle['quote']}",
            "",
            f"- Source: [{puzzle['sourceTitle']}]({puzzle['sourceUrl']}) ({puzzle['date']})",
            f"- Meaning: **{b.meaning.label}** — classifier scores: "
            + ", ".join(f"{label} {score:.2f}" for label, score in scores),
            f"- Euphemisms found: {', '.join(dict.fromkeys(b.phrases))}",
        ]
        if b.new_company:
            c = b.company
            where = f"[Wikidata {b.facts.qid}]({b.facts.url})" if b.facts else "brands.toml"
            employees = (
                f", {b.facts.employees:,} employees per "
                + (f"[{b.facts.employees_source}]({b.facts.employees_url})" if b.facts.employees_url else b.facts.employees_source)
                if b.facts and b.facts.employees
                else ""
            )
            year = f" ({b.facts.employees_year})" if b.facts and b.facts.employees_year else ""
            lines.append(
                f"- New company `{c['id']}`: {c['country']}, founded {c['founded']}, "
                f"band {c['employeesBand']}{employees}{year} — from {where}"
            )
        lines += [f"- ⚠️ {note}" for note in b.notes]
        lines.append("")
    if skipped:
        lines += ["<details><summary>Announcements skipped</summary>", ""]
        lines += [f"- {s}" for s in skipped[:100]]
        lines += ["", "</details>", ""]
    lines.append(CHECKLIST)
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO, format="%(levelname)s %(message)s")
    logging.getLogger("trafilatura").setLevel(logging.CRITICAL)  # noisy about odd HTML it still reads
    config = load_config(args.brands, args.repo_root)
    content = Content(args.repo_root)
    if args.proposed:
        content.load_proposed(args.proposed)
    carried: list[dict] = []
    if args.command == "run":
        carried = content.carry_over(args.carry_puzzles, args.carry_companies)
        documents = fetch_documents(args, config)
        max_new = args.max_new
    else:
        documents = [url_document(args, config)]
        max_new = 1
    builder = Builder(content, classify.ZeroShotClassifier(args.model))
    chosen, skipped = build_all(builder, documents, max_new)

    added = []
    for b in chosen:
        content.add_company(b.company)
        added.append((content.add_puzzle(b.puzzle), b))
    text = report(added, carried, skipped)
    if args.report:
        args.report.write_text(text, encoding="utf-8")
    if args.dry_run:
        import json

        print(json.dumps([p for p, _ in added], indent=2, ensure_ascii=False))
        print(text)
    elif added or carried:
        content.save(prettier=not args.no_prettier)
    log.info(
        "Added %d puzzle(s), kept %d from earlier, skipped %d announcement(s)", len(added), len(carried), len(skipped)
    )
    return 0
