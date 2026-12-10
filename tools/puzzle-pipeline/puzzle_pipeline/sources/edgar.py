"""SEC EDGAR: every 8-K and 6-K filing of the watched brands, read as press releases (exhibit 99) and,
for filings whose own text is the announcement, the filing itself."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from puzzle_pipeline import http
from puzzle_pipeline.config import Brand
from puzzle_pipeline.documents import Document, html_to_paragraphs

log = logging.getLogger(__name__)

TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik}.json"
FILING_URL = "https://www.sec.gov/Archives/edgar/data/{cik}/{folder}/"
INDEX_URL = FILING_URL + "{accession}-index.html"
FORMS = {"8-K", "8-K/A", "6-K", "6-K/A"}
FORM_NAMES = {"8-K": "Form 8-K", "8-K/A": "Form 8-K/A", "6-K": "Form 6-K", "6-K/A": "Form 6-K/A"}
# 8-K items whose own text is the company's announcement, not a cover sheet: 1.05 a cybersecurity
# incident, 2.05 costs of an exit (closures, job cuts). A 6-K without exhibits is read too: foreign
# companies often put the whole announcement in the 6-K itself.
BODY_ITEMS = {"1.05", "2.05"}
DOCUMENT_SUFFIXES = (".htm", ".html", ".txt")


@dataclass(frozen=True)
class Filing:
    brand: Brand
    cik: str  # without leading zeros, as in archive URLs
    accession: str  # 0000037996-26-000197
    form: str
    filed: str  # YYYY-MM-DD
    items: frozenset[str]

    @property
    def index_url(self) -> str:
        return INDEX_URL.format(cik=self.cik, folder=self.accession.replace("-", ""), accession=self.accession)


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


def filings_in(submissions: dict, brand: Brand, cik: str, start: date, end: date) -> list[Filing]:
    """The brand's 8-K and 6-K filings dated from `start` to `end`, from its EDGAR submissions JSON."""
    recent = submissions.get("filings", {}).get("recent", {})
    found = []
    for i, form in enumerate(recent.get("form", [])):
        filed = recent["filingDate"][i]
        if form not in FORMS or not (start.isoformat() <= filed <= end.isoformat()):
            continue
        raw_items = recent.get("items", [])[i] if i < len(recent.get("items", [])) else ""
        items = frozenset(x.strip() for x in raw_items.split(",") if x.strip())
        found.append(Filing(brand, str(int(cik)), recent["accessionNumber"][i], form, filed, items))
    return found


def documents_in_index(html: str, filing: Filing) -> list[tuple[str, bool]]:
    """(URL, is_exhibit) for the filing's press releases (EX-99 exhibits) and, when it is the
    announcement itself, the filing's own text, read from the filing's index page."""
    exhibits: list[str] = []
    body: str | None = None
    soup = BeautifulSoup(html, "html.parser")
    table = soup.find("table", class_="tableFile")
    for row in table.find_all("tr") if table else []:
        cells = row.find_all("td")
        link = row.find("a")
        if len(cells) < 4 or link is None:
            continue
        doc_type = cells[3].get_text(strip=True).upper()
        href = link["href"].removeprefix("/ix?doc=")
        if not href.lower().endswith(DOCUMENT_SUFFIXES):
            continue
        url = urljoin("https://www.sec.gov/", href)
        if doc_type.startswith("EX-99"):
            exhibits.append(url)
        elif doc_type.removesuffix("/A") == filing.form.removesuffix("/A"):
            body = body or url
    # A 6-K with exhibits is only their cover sheet; an 8-K body is read only for BODY_ITEMS.
    read_body = body and (filing.items & BODY_ITEMS or (filing.form.startswith("6-K") and not exhibits))
    return [(url, True) for url in exhibits] + ([(body, False)] if read_body else [])


def fetch(brands: list[Brand], start: date, end: date) -> list[Document]:
    if "@" not in http.sec_user_agent():
        log.warning("Skipping EDGAR: the SEC requires a contact email in PIPELINE_USER_AGENT")
        return []
    by_cik = ciks_for(brands)

    def company_filings(cik: str) -> list[Filing]:
        try:
            data = http.get(SUBMISSIONS_URL.format(cik=cik)).json()
        except Exception as error:  # one company failing must not stop the others
            log.warning("EDGAR filings of %s failed: %s", by_cik[cik].name, error)
            return []
        return filings_in(data, by_cik[cik], cik, start, end)

    filings = [f for group in http.map_concurrently(company_filings, list(by_cik)) for f in group]

    def filing_documents(filing: Filing) -> list[tuple[Filing, str, bool]]:
        try:
            return [(filing, *found) for found in documents_in_index(http.get(filing.index_url).text, filing)]
        except Exception as error:
            log.warning("Could not read %s: %s", filing.index_url, error)
            return []

    wanted = [d for group in http.map_concurrently(filing_documents, filings) for d in group]

    def document(item: tuple[Filing, str, bool]) -> Document | None:
        filing, url, is_exhibit = item
        try:
            paragraphs = html_to_paragraphs(http.get(url).text)
        except Exception as error:
            log.warning("Could not fetch %s: %s", url, error)
            return None
        form = FORM_NAMES.get(filing.form, filing.form)
        what = f"press release, SEC {form} exhibit" if is_exhibit else f"SEC {form}"
        return Document(
            brand=filing.brand,
            url=url,
            title=f"{filing.brand.name} {what} ({filing.filed})",
            date=filing.filed,
            paragraphs=paragraphs,
            kind="official",
            source="edgar",
        )

    documents = [d for d in http.map_concurrently(document, wanted) if d is not None]
    log.info("EDGAR: %d documents from %d filings of %d companies", len(documents), len(filings), len(by_cik))
    return documents
