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
    def read_feed(item: tuple[Brand, str]) -> list[tuple[Brand, dict, date]]:
        brand, feed_url = item
        try:
            feed = feedparser.parse(http.get(feed_url).content)
        except Exception as error:
            log.warning("Feed %s failed: %s", feed_url, error)
            return []
        posts = []
        for entry in feed.entries:
            day = entry_date(entry)
            if day and start <= day <= end and entry.get("link", "").startswith("https://"):
                posts.append((brand, entry, day))
        return posts

    feeds = [(brand, url) for brand in brands for url in brand.feeds]
    posts = [p for group in http.map_concurrently(read_feed, feeds) for p in group]

    def read_post(post: tuple[Brand, dict, date]) -> Document | None:
        brand, entry, day = post
        try:
            paragraphs = html_to_paragraphs(http.get(entry["link"]).text)
        except Exception as error:
            log.warning("Could not fetch %s: %s", entry["link"], error)
            return None
        return Document(
            brand=brand,
            url=entry["link"],
            title=clean(entry.get("title", "")) or f"{brand.name} newsroom",
            date=day.isoformat(),
            paragraphs=paragraphs,
            kind="official",
            source="rss",
        )

    documents = [d for d in http.map_concurrently(read_post, posts) if d is not None]
    log.info("RSS: %d newsroom posts from %d feeds", len(documents), len(feeds))
    return documents
