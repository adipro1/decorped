"""SEC EDGAR: press releases (exhibit 99) attached to 8-K and 6-K filings of the watched brands."""
from __future__ import annotations

import logging
from datetime import date

from puzzle_pipeline import http
from puzzle_pipeline.config import Brand
from puzzle_pipeline.documents import Document, html_to_paragraphs

log = logging.getLogger(__name__)

SEARCH_URL = "https://efts.sec.gov/LATEST/search-index"
TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
ARCHIVE_URL = "https://www.sec.gov/Archives/edgar/data/{cik}/{folder}/{filename}"
FORM_NAMES = {"8-K": "Form 8-K", "8-K/A": "Form 8-K/A", "6-K": "Form 6-K", "6-K/A": "Form 6-K/A"}


def ciks_for(brands: list[Brand]) -> dict[str, Brand]:
    """Maps 10-digit CIKs to brands, using the SEC's ticker list."""
    tickers = {
        row["ticker"].upper(): f'{row["cik_str"]:010d}'
        for row in http.get(TICKERS_URL).json().values()
    }
    result = {}
    for brand in brands:
        if not brand.ticker:
            continue
        cik = tickers.get(brand.ticker.upper())
        if cik:
            result[cik] = brand
        else:
            log.warning("No SEC CIK for ticker %s (%s)", brand.ticker, brand.name)
    return result


def search_hits(phrases: list[str], ciks: list[str], start: date, end: date) -> list[dict]:
    """Full-text search hits for any phrase, in 8-K/6-K filings of the given companies."""
    hits: dict[str, dict] = {}
    for phrase in phrases:
        params = {
            "q": f'"{phrase}"',
            "forms": "8-K,6-K",
            "ciks": ",".join(ciks),
            "dateRange": "custom",
            "startdt": start.isoformat(),
            "enddt": end.isoformat(),
        }
        try:
            data = http.get(SEARCH_URL, params=params).json()
        except Exception as error:  # one failing phrase must not stop the run
            log.warning("EDGAR search for %r failed: %s", phrase, error)
            continue
        for hit in data.get("hits", {}).get("hits", []):
            hits.setdefault(hit["_id"], hit)
    return list(hits.values())


def hit_url(hit: dict) -> str:
    adsh, filename = hit["_id"].split(":", 1)
    cik = int(hit["_source"]["ciks"][0])
    return ARCHIVE_URL.format(cik=cik, folder=adsh.replace("-", ""), filename=filename)


def fetch(brands: list[Brand], phrases: list[str], start: date, end: date) -> list[Document]:
    if "@" not in http.sec_user_agent():
        log.warning("Skipping EDGAR: the SEC requires a contact email in PIPELINE_USER_AGENT")
        return []
    by_cik = ciks_for(brands)
    if not by_cik:
        return []
    documents = []
    for hit in search_hits(phrases, list(by_cik), start, end):
        src = hit["_source"]
        if not str(src.get("file_type", "")).upper().startswith("EX-99"):
            continue  # only press-release exhibits; the 8-K body is legal boilerplate
        brand = next((by_cik[c] for c in src.get("ciks", []) if c in by_cik), None)
        if brand is None:
            continue
        url = hit_url(hit)
        try:
            paragraphs = html_to_paragraphs(http.get(url).text)
        except Exception as error:
            log.warning("Could not fetch %s: %s", url, error)
            continue
        form = FORM_NAMES.get(src.get("form", ""), src.get("form", "filing"))
        documents.append(
            Document(
                brand=brand,
                url=url,
                title=f"{brand.name} press release, SEC {form} exhibit ({src['file_date']})",
                date=src["file_date"],
                paragraphs=paragraphs,
                kind="official",
                source="edgar",
            )
        )
    log.info("EDGAR: %d press releases", len(documents))
    return documents
