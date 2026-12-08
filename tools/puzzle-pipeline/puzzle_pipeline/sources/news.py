"""News outlets (found through GDELT) quoting a company: only the words inside quotation marks count."""
from __future__ import annotations

import logging
import re
from datetime import date, datetime
from urllib.parse import urlparse

from puzzle_pipeline import http
from puzzle_pipeline.config import Brand
from puzzle_pipeline.documents import Document, clean, html_to_paragraphs

log = logging.getLogger(__name__)

GDELT_URL = "https://api.gdeltproject.org/api/v2/doc/doc"
# After this many failed GDELT searches in a row, the news source stops searching. A failed search
# takes a minute or more with its retries, so an unreachable GDELT would otherwise stall the run.
MAX_FAILURES_IN_A_ROW = 3
QUOTE_RE = re.compile(r"[“\"]([^“”\"]{25,600})[”\"]")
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


def quoted_segments(paragraphs: list[str], brand: Brand) -> list[str]:
    """Quoted text attributed to the brand, in article order."""
    segments = []
    for p in paragraphs:
        names_company = any(n.casefold() in p.casefold() for n in brand.names)
        attributed = ATTRIBUTION_RE.search(p) or (names_company and SAID_RE.search(p))
        if not attributed or OTHER_SPEAKER_RE.search(p):
            continue
        for match in QUOTE_RE.finditer(p):
            text = clean(match.group(1)).rstrip(",")
            if len(text.split()) >= 6:
                segments.append(text)
    return segments


def allowed(url: str, domains: tuple[str, ...]) -> bool:
    host = (urlparse(url).hostname or "").removeprefix("www.")
    return url.startswith("https://") and any(host == d or host.endswith("." + d) for d in domains)


def fetch(brands: list[Brand], domains: tuple[str, ...], start: date, end: date) -> list[Document]:
    documents = []
    failures_in_a_row = 0
    for brand in brands:
        if failures_in_a_row == MAX_FAILURES_IN_A_ROW:
            log.warning(
                "GDELT failed %d times in a row: skipping news for the other brands", MAX_FAILURES_IN_A_ROW
            )
            break
        params = {
            "query": f'"{brand.name}" sourcelang:english',
            "mode": "artlist",
            "format": "json",
            "maxrecords": "75",
            "startdatetime": start.strftime("%Y%m%d000000"),
            "enddatetime": end.strftime("%Y%m%d235959"),
        }
        try:
            articles = http.get(GDELT_URL, params=params).json().get("articles", [])
        except Exception as error:
            log.warning("GDELT search for %s failed: %s", brand.name, error)
            failures_in_a_row += 1
            continue
        failures_in_a_row = 0
        for article in articles:
            url = article.get("url", "")
            if not allowed(url, domains):
                continue
            try:
                segments = quoted_segments(html_to_paragraphs(http.get(url).text), brand)
            except Exception as error:
                log.warning("Could not fetch %s: %s", url, error)
                continue
            if not segments:
                continue
            seen = article.get("seendate", "")
            day = datetime.strptime(seen[:8], "%Y%m%d").date() if seen else end
            documents.append(
                Document(
                    brand=brand,
                    url=url,
                    title=clean(article.get("title", "")) or urlparse(url).hostname or url,
                    date=day.isoformat(),
                    paragraphs=segments,
                    kind="news",
                    source="news",
                )
            )
    log.info("News: %d articles quoting a watched company", len(documents))
    return documents
