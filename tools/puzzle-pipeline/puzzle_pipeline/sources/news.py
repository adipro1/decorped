"""News outlets (found through Bing News search) quoting a company: only the words inside quotation
marks count."""
from __future__ import annotations

import calendar
import logging
import re
import time
from datetime import date
from urllib.parse import parse_qs, urlparse

import feedparser

from puzzle_pipeline import http
from puzzle_pipeline.config import Brand
from puzzle_pipeline.documents import Document, clean, html_to_paragraphs, mentions

log = logging.getLogger(__name__)

# Bing's news search answers with RSS. Even when asked for 50 results (`count`), a search returns only
# a dozen or so recent articles, so the pipeline runs one search per brand and topic in
# `news_queries` (brands.toml).
BING_URL = "https://www.bing.com/news/search"

QUOTE_RE = re.compile(r"[“\"]([^“”\"]{25,600})[”\"]")
OPENING_MARKS = "“\""
# The paragraph around a quote must attribute it to the company, not to an analyst or a union.
ATTRIBUTION_RE = re.compile(
    r"\b(spokes(?:person|woman|man)|statement|memo|blog post|letter to|the company said|company said|"
    r"chief executive|CEO|told (?:employees|staff)|in an email to)\b",
    re.I,
)
SAID_RE = re.compile(r"\b(said|says|wrote|announced)\b", re.I)
# Quotes from these people are not the company's words, even in a paragraph that names the company.
OTHER_SPEAKER_RE = re.compile(
    r"\b(analysts?|union|critics?|experts?|professor|lawmakers?|senator|regulators?|customers?|users?|"
    r"fans?|players?|investors?|rivals?|competitors?|lawyers?|attorneys?)\b",
    re.I,
)


def _attributes(paragraph: str, brand: Brand) -> bool:
    """The paragraph credits its quotes to the company and to no outside speaker."""
    names_company = any(mentions(paragraph, n) for n in brand.names)
    attributed = ATTRIBUTION_RE.search(paragraph) or (names_company and SAID_RE.search(paragraph))
    return bool(attributed) and not OTHER_SPEAKER_RE.search(paragraph)


def quoted_segments(paragraphs: list[str], brand: Brand) -> list[str]:
    """Quoted text attributed to the brand, in article order.

    A paragraph that is itself one long quotation (it opens with a quotation mark and has no attribution
    of its own, as when an article reproduces a memo) takes its attribution from the paragraph before
    it. When such a quotation runs on into the next paragraph, the paragraph has no closing mark."""
    segments = []
    previous_attributes = False
    for p in paragraphs:
        attributes = _attributes(p, brand)
        quotes = [m.group(1) for m in QUOTE_RE.finditer(p)]
        standalone = p[:1] in OPENING_MARKS and not SAID_RE.search(p) and not ATTRIBUTION_RE.search(p)
        if standalone and previous_attributes and not OTHER_SPEAKER_RE.search(p):
            if not quotes:  # the quotation continues in the next paragraph: no closing mark here
                quotes = [p[1:]]
            attributes = True
        if attributes:
            for text in quotes:
                text = clean(text).rstrip(",")
                if len(text.split()) >= 6:
                    segments.append(text)
        # A run of quoted paragraphs keeps the attribution of the paragraph that introduced it.
        previous_attributes = attributes
    return segments


def allowed(url: str, domains: tuple[str, ...]) -> bool:
    host = (urlparse(url).hostname or "").removeprefix("www.")
    return url.startswith("https://") and any(host == d or host.endswith("." + d) for d in domains)


def article_url(link: str) -> str:
    """The publisher's URL: Bing links go through a click counter that carries it in `url`."""
    parsed = urlparse(link)
    if (parsed.hostname or "").endswith("bing.com"):
        return parse_qs(parsed.query).get("url", [""])[0]
    return link


def search(query: str) -> list[dict]:
    """One news search: entries with the publisher's `url`, `title` and publication `date`."""
    feed = feedparser.parse(http.get(BING_URL, params={"q": query, "format": "rss", "count": "50"}).content)
    found = []
    for entry in feed.entries:
        parsed = entry.get("published_parsed")
        found.append(
            {
                "url": article_url(entry.get("link", "")),
                "title": clean(entry.get("title", "")),
                "date": date(*time.gmtime(calendar.timegm(parsed))[:3]) if parsed else None,
            }
        )
    return found


def fetch(
    brands: list[Brand], domains: tuple[str, ...], queries: tuple[str, ...], start: date, end: date
) -> list[Document]:
    searches = [(brand, f'"{brand.name}" ({topic})') for brand in brands for topic in queries]

    def run(item: tuple[Brand, str]) -> list[tuple[Brand, dict]]:
        brand, query = item
        try:
            return [(brand, article) for article in search(query)]
        except Exception as error:  # one failed search must not stop the others
            log.warning("News search %s failed: %s", query, error)
            return []

    articles: dict[str, tuple[Brand, dict]] = {}
    for brand, article in (found for group in http.map_concurrently(run, searches) for found in group):
        url, day = article["url"], article["date"]
        # An article found for two brands belongs to the first; most are about one company anyway.
        if allowed(url, domains) and day and start <= day <= end and url not in articles:
            articles[url] = (brand, article)

    def read(item: tuple[str, tuple[Brand, dict]]) -> Document | None:
        url, (brand, article) = item
        try:
            paragraphs = html_to_paragraphs(http.get(url).text)
        except Exception as error:
            log.warning("Could not fetch %s: %s", url, error)
            return None
        # The article must be about the brand: a spokesperson quoted in it could speak for anyone.
        if not any(mentions(" ".join([article["title"], *paragraphs]), n) for n in brand.names):
            return None
        segments = quoted_segments(paragraphs, brand)
        if not segments:
            return None
        return Document(
            brand=brand,
            url=url,
            title=article["title"] or urlparse(url).hostname or url,
            date=article["date"].isoformat(),
            paragraphs=segments,
            kind="news",
            source="news",
            context=paragraphs,
        )

    documents = [d for d in http.map_concurrently(read, list(articles.items())) if d is not None]
    log.info(
        "News: %d articles quoting a watched company, from %d searches finding %d articles",
        len(documents),
        len(searches),
        len(articles),
    )
    return documents
