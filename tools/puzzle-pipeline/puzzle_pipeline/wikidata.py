"""Company facts from Wikidata: country of headquarters, year founded, employee count, owned brands."""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field

from puzzle_pipeline import http
from puzzle_pipeline.config import Brand

log = logging.getLogger(__name__)

SPARQL_URL = "https://query.wikidata.org/sparql"
SPARQL_TIMEOUT = (10, 60)
WIKIPEDIA_API = "https://en.wikipedia.org/w/api.php"
SEARCH_URL = "https://www.wikidata.org/w/api.php"
COMPANY_WORDS = re.compile(
    r"company|corporation|conglomerate|manufacturer|maker|developer|publisher|retailer|chain|"
    r"brand|business|operator|provider|platform|service|franchise|automaker|studio",
    re.I,
)


@dataclass
class Facts:
    qid: str
    country: str | None = None
    founded: int | None = None
    employees: int | None = None
    employees_year: int | None = None
    employees_source: str = "Wikidata"
    employees_url: str | None = None
    related_names: list[str] = field(default_factory=list)

    @property
    def url(self) -> str:
        return f"https://www.wikidata.org/wiki/{self.qid}"


def employees_band(employees: int) -> int:
    """Band 1–6 as defined by EMPLOYEES_BANDS in src/shared/types.ts."""
    for band, limit in ((1, 1_000), (2, 10_000), (3, 50_000), (4, 100_000)):
        if employees < limit:
            return band
    return 5 if employees <= 500_000 else 6


def sparql(query: str) -> list[dict]:
    # The query service often needs more than the default 20 seconds to answer.
    data = http.get(SPARQL_URL, params={"query": query, "format": "json"}, timeout=SPARQL_TIMEOUT).json()
    return [{k: v["value"] for k, v in row.items()} for row in data["results"]["bindings"]]


def find_item(brand: Brand) -> str | None:
    if brand.wikidata:
        return brand.wikidata
    if brand.ticker:
        rows = sparql(
            f"""SELECT ?item (COUNT(?p) AS ?n) WHERE {{
              ?item p:P414 ?listing . ?listing pq:P249 "{brand.ticker}" . ?item ?p ?o .
            }} GROUP BY ?item ORDER BY DESC(?n) LIMIT 1"""
        )
        if rows:
            return rows[0]["item"].rsplit("/", 1)[-1]
    params = {"action": "wbsearchentities", "search": brand.name, "language": "en", "format": "json", "limit": 10}
    for result in http.get(SEARCH_URL, params=params).json().get("search", []):
        if COMPANY_WORDS.search(result.get("description", "")):
            return result["id"]
    return None


def parse_facts(qid: str, rows: list[dict], related: list[dict]) -> Facts:
    """Picks the earliest founding year, the headquarters' country (else the item's country), and the
    most recent employee count."""
    facts = Facts(qid)
    years = [int(r["inception"][:4].lstrip("+")) for r in rows if "inception" in r]
    facts.founded = min(years) if years else None
    hq = [r["hqCountry"] for r in rows if "hqCountry" in r]
    country = [r["country"] for r in rows if "country" in r]
    facts.country = (hq or country or [None])[0]
    counts = [
        (int(r["employeesDate"][:4]) if "employeesDate" in r else 0, float(r["employees"]))
        for r in rows
        if "employees" in r
    ]
    if counts:
        year, count = max(counts)
        facts.employees, facts.employees_year = int(count), year or None
    names = {r["label"] for r in related if "label" in r and len(r["label"]) >= 3}
    facts.related_names = sorted(names)
    return facts


def infobox_employees(wikitext: str) -> tuple[int, int | None] | None:
    """Employee count (and its year, when given) from the `num_employees` field of a Wikipedia infobox."""
    match = re.search(r"\|\s*num_employees\s*=\s*(.+)", wikitext)
    if not match:
        return None
    value = re.sub(r"<ref[^>]*/>|<ref.*?</ref>|<!--.*?-->", "", match.group(1))
    number = re.search(r"(\d{1,3}(?:,\d{3})+|\d+)", value)
    if not number:
        return None
    year = re.search(r"\b(19|20)\d\d\b", value[number.end() :])
    return int(number.group(1).replace(",", "")), int(year.group(0)) if year else None


def wikipedia_employees(qid: str, name: str) -> tuple[int, int | None, str] | None:
    """Fallback for items without an employee count: the infobox of the item's English Wikipedia
    article, or of the article called `name` when the item has none."""
    rows = sparql(
        f"""SELECT ?title WHERE {{ ?article schema:about wd:{qid} ;
          schema:isPartOf <https://en.wikipedia.org/> ; schema:name ?title }}"""
    )
    title = rows[0]["title"] if rows else name
    params = {
        "action": "parse",
        "page": title,
        "prop": "wikitext",
        "section": 0,
        "redirects": 1,
        "format": "json",
        "formatversion": 2,
    }
    parsed = http.get(WIKIPEDIA_API, params=params).json().get("parse", {})
    title, wikitext = parsed.get("title", title), parsed.get("wikitext", "")
    found = infobox_employees(wikitext)
    if not found:
        return None
    url = "https://en.wikipedia.org/wiki/" + title.replace(" ", "_")
    return found[0], found[1], url


def facts_for(brand: Brand) -> Facts | None:
    qid = find_item(brand)
    if not qid:
        log.warning("No Wikidata item for %s", brand.name)
        return None
    rows = sparql(
        f"""SELECT ?inception ?hqCountry ?country ?employees ?employeesDate WHERE {{
          OPTIONAL {{ wd:{qid} wdt:P571 ?inception }}
          OPTIONAL {{ wd:{qid} wdt:P159 ?hq . ?hq wdt:P17 ?hqc . ?hqc wdt:P297 ?hqCountry }}
          OPTIONAL {{ wd:{qid} wdt:P17 ?c . ?c wdt:P297 ?country }}
          OPTIONAL {{ wd:{qid} p:P1128 ?st . ?st ps:P1128 ?employees . ?st wikibase:rank ?rank .
                     FILTER(?rank != wikibase:DeprecatedRank) OPTIONAL {{ ?st pq:P585 ?employeesDate }} }}
        }}"""
    )
    related = sparql(
        f"""SELECT DISTINCT ?label WHERE {{
          VALUES ?prop {{ wdt:P355 wdt:P1830 wdt:P1716 wdt:P1056 }}
          wd:{qid} ?prop ?x . ?x rdfs:label ?label . FILTER(LANG(?label) = "en")
        }} LIMIT 400"""
    )
    facts = parse_facts(qid, rows, related)
    if facts.employees is None and (found := wikipedia_employees(qid, brand.name)):
        facts.employees, facts.employees_year, facts.employees_url = found
        facts.employees_source = "Wikipedia"
    return facts
