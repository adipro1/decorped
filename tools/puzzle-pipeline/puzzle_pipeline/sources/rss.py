"""Official newsroom RSS/Atom feeds listed in brands.toml."""
from __future__ import annotations

import calendar
import logging
import time
from datetime import date

import feedparser

from puzzle_pipeline import http
from puzzle_pipeline.config import Brand
from puzzle_pipeline.documents import Document, clean, html_to_paragraphs

log = logging.getLogger(__name__)


def entry_date(entry) -> date | None:
    parsed = entry.get("published_parsed") or entry.get("updated_parsed")
    return date(*time.gmtime(calendar.timegm(parsed))[:3]) if parsed else None


def fetch(brands: list[Brand], start: date, end: date) -> list[Document]:
    documents = []
    for brand in brands:
        for feed_url in brand.feeds:
            try:
                feed = feedparser.parse(http.get(feed_url).content)
            except Exception as error:
                log.warning("Feed %s failed: %s", feed_url, error)
                continue
            for entry in feed.entries:
                day = entry_date(entry)
                link = entry.get("link", "")
                if not day or not (start <= day <= end) or not link.startswith("https://"):
                    continue
                try:
                    paragraphs = html_to_paragraphs(http.get(link).text)
                except Exception as error:
                    log.warning("Could not fetch %s: %s", link, error)
                    continue
                documents.append(
                    Document(
                        brand=brand,
                        url=link,
                        title=clean(entry.get("title", "")) or f"{brand.name} newsroom",
                        date=day.isoformat(),
                        paragraphs=paragraphs,
                        kind="official",
                        source="rss",
                    )
                )
    log.info("RSS: %d newsroom posts", len(documents))
    return documents
