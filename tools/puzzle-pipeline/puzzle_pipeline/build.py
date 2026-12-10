"""Turns one announcement into a puzzle: quote, reveal steps, meaning options, explanation, company."""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Iterable

from puzzle_pipeline import classify, explain, http, topics, wikidata
from puzzle_pipeline.config import Brand
from puzzle_pipeline.content import Content, problems, slug
from puzzle_pipeline.documents import Document, mentions, nlp, plain, split_sentences
from puzzle_pipeline.euphemism import (
    BOILERPLATE,
    MIN_SCORE,
    MIN_SCORE_IN_BAD_NEWS,
    Pick,
    could_score,
    pick_quote,
    trim_quote_marks,
)
from puzzle_pipeline.mask import Masker, name_pattern

log = logging.getLogger(__name__)

MAX_STEPS, MIN_STEPS, MAX_STEP_WORDS = 5, 3, 110
CONTEXT = 3  # sentences on each side given to the classifier
QUOTE_ENTITIES = {"PERSON", "ORG", "PRODUCT", "WORK_OF_ART"}


@dataclass
class Built:
    puzzle: dict
    company: dict
    new_company: bool
    meaning: classify.Meaning
    phrases: tuple[str, ...]
    score: float
    facts: wikidata.Facts | None
    stated: list[str] = field(default_factory=list)  # meanings the document states plainly (topics.stated)
    notes: list[str] = field(default_factory=list)


class Skip(Exception):
    """An announcement that cannot become a puzzle; the message is the reason. `final` is False when a
    later run may decide otherwise (a failed lookup, facts missing from brands.toml), so the reason is
    not remembered between runs."""

    def __init__(self, reason: str, final: bool = True):
        super().__init__(reason)
        self.final = final


def reveal_windows(pick: Pick, count: int, fits=lambda lo, hi: True) -> list[tuple[int, int]]:
    """Sentence ranges for the reveal steps: the quote plus one more neighbouring sentence each step,
    alternating after and before it. When the sentence on the preferred side would make the step too
    long (`fits(lo, hi)` is False) or does not exist, the step takes the other side instead."""
    lo, hi = pick.start, pick.end
    windows = []
    after = True
    while len(windows) < MAX_STEPS:
        options = [(lo, hi + 1), (lo - 1, hi)] if after else [(lo - 1, hi), (lo, hi + 1)]
        step = next(((a, b) for a, b in options if a >= 0 and b < count and fits(a, b)), None)
        if step is None:
            break
        lo, hi = step
        windows.append(step)
        after = not after
    return windows


def full_text(doc: Document) -> str:
    """Title, the company's words and, for a news article, the article around them."""
    return " ".join([doc.title, *doc.paragraphs, *doc.context])


# An SEC filing reports results every quarter, so its figures and the accounting notes around them
# always contain words such as "decline" and "loss". In a filing only a topic other than falling
# profits (layoffs, closures, something cancelled), stated outside that standard wording, counts as
# stated bad news.
FINANCIAL = ("Profits falling",)


def plain_rules(doc: Document) -> dict:
    """The `ignore` and `skip` arguments of topics.plain_sentences for `doc`."""
    return {"ignore": FINANCIAL, "skip": BOILERPLATE} if doc.source == "edgar" else {}


def needed(doc: Document) -> float:
    """The score the quote needs (see euphemism.MIN_SCORE_IN_BAD_NEWS)."""
    bad_news = topics.states_bad_news(doc.title, [*doc.paragraphs, *doc.context], **plain_rules(doc))
    return MIN_SCORE_IN_BAD_NEWS if bad_news else MIN_SCORE


def locate(sentences: list[str], quote_sentences: list[str]) -> tuple[int, int] | None:
    """The range of `sentences` (a news article) that holds the quote's first and last sentence."""
    first, last = plain(quote_sentences[0]), plain(quote_sentences[-1])
    start = next((i for i, s in enumerate(sentences) if first in plain(s)), None)
    if start is None:
        return None
    end = next((i for i in range(start, len(sentences)) if last in plain(sentences[i])), None)
    return None if end is None else (start, end)


class Builder:
    def __init__(self, content: Content, classifier: classify.Classifier, use_wikidata: bool = True):
        self.content = content
        self.classifier = classifier
        self.use_wikidata = use_wikidata
        self._facts: dict[str, wikidata.Facts | None] = {}
        self._facts_errors: dict[str, str] = {}

    def facts(self, brand: Brand) -> wikidata.Facts | None:
        if not self.use_wikidata:
            return None
        if brand.name not in self._facts:
            self.prefetch_facts([brand])
        return self._facts[brand.name]

    def prefetch_facts(self, brands: Iterable[Brand]) -> None:
        """Looks up the facts of every brand not looked up yet, many at a time."""
        if not self.use_wikidata:
            return
        todo = list({b.name: b for b in brands if b.name not in self._facts}.values())

        def lookup(brand: Brand) -> tuple[wikidata.Facts | None, str | None]:
            try:
                return wikidata.facts_for(brand), None
            except Exception as error:
                log.warning("Wikidata lookup for %s failed: %s", brand.name, error)
                return None, type(error).__name__

        for brand, (facts, error) in zip(todo, http.map_concurrently(lookup, todo)):
            self._facts[brand.name] = facts
            if error:
                self._facts_errors[brand.name] = error

    def company(self, brand: Brand, facts: wikidata.Facts | None) -> tuple[dict, bool]:
        existing = self.content.company_for(brand)
        if existing:
            return existing, False
        country = brand.country or (facts.country if facts else None)
        founded = brand.founded or (facts.founded if facts else None)
        band = brand.employees_band or (
            wikidata.employees_band(facts.employees) if facts and facts.employees else None
        )
        missing = [k for k, v in (("country", country), ("founded", founded), ("employeesBand", band)) if not v]
        if missing and brand.name in self._facts_errors:
            raise Skip(
                f"{brand.name}: the Wikidata lookup failed ({self._facts_errors[brand.name]}); a later run "
                f"can try again, or add {', '.join(missing)} in brands.toml",
                final=False,
            )
        if missing:
            raise Skip(f"{brand.name}: Wikidata has no {', '.join(missing)} (add it in brands.toml)", final=False)
        return {
            "id": slug(brand.name),
            "name": brand.name,
            "aliases": list(brand.aliases),
            "industry": brand.industry,
            "country": country,
            "founded": founded,
            "employeesBand": band,
        }, True

    def _pick(self, doc: Document, company_names: list[str], product_names: list[str]) -> Pick:
        products = [name_pattern(n, True) for n in product_names if len(n) >= 3]

        def forbidden(text: str) -> bool:
            if any(mentions(text, n) for n in company_names) or any(p.search(text) for p in products):
                return True
            return any(e.label_ in QUOTE_ENTITIES for e in nlp()(text).ents)

        # News articles often quote part of a statement, so a quote may start mid-sentence there.
        pick = pick_quote(doc.sentences, forbidden, needed(doc), fragments=doc.kind == "news")
        if pick is None:
            raise Skip("no euphemistic sentence")
        return pick

    def prepare(self, doc: Document) -> None:
        """The checks that need no network and no classifier; raises Skip. It picks the quote with
        the names in brands.toml and companies.json only: names from Wikidata can only forbid more
        sentences, so a document without a quote here never gets one."""
        if self.content.has_source(doc.url):
            raise Skip("already used or proposed")
        # Most announcements are good news: a regex check rules them out before the slower steps.
        if not could_score(full_text(doc), needed(doc)):
            raise Skip("no euphemistic sentence")
        doc.sentences = doc.sentences or split_sentences(doc.paragraphs)
        known = self.content.company_for(doc.brand)
        self._pick(doc, [*doc.brand.names, *(known["aliases"] if known else [])], list(doc.brand.products))

    def build(self, doc: Document) -> Built:
        # Repeats prepare() so build() also works alone (from-url, tests); after build_all's own
        # prepare pass the sentences are already split, so only the quick checks run again.
        self.prepare(doc)
        brand = doc.brand
        facts = self.facts(brand)
        company, new_company = self.company(brand, facts)
        company_names = [company["name"], *company["aliases"], *brand.names]
        product_names = [*brand.products, *(facts.related_names if facts else [])]
        pick = self._pick(doc, company_names, product_names)
        quote = trim_quote_marks(" ".join(doc.sentences[pick.start : pick.end + 1]))
        if self.content.has_quote(quote):
            raise Skip("quote already in puzzles.json")

        # The reveal steps show more of the text around the quote: the announcement itself, or for a
        # news article the article's own sentences around the quoted words.
        sentences, lo, hi = doc.sentences, pick.start, pick.end
        from_article = False
        if doc.context:
            article = split_sentences(doc.context)
            if found := locate(article, doc.sentences[pick.start : pick.end + 1]):
                sentences, (lo, hi), from_article = article, found, True
        around = Pick(lo, hi, pick.score, pick.phrases)

        masker = Masker(company_names, product_names, brand.ticker)
        masked: dict[int, str] = {}

        def step_text(a: int, b: int) -> str:
            for i in range(a, b + 1):
                if i not in masked:
                    masked[i] = masker.mask(sentences[i])
            return " ".join(masked[i] for i in range(a, b + 1))

        def fits(a: int, b: int) -> bool:
            return len(step_text(a, b).split()) <= MAX_STEP_WORDS

        windows = reveal_windows(around, len(sentences), fits)
        steps = [step_text(a, b) for a, b in windows]
        if len(steps) < MIN_STEPS:
            raise Skip(f"only {len(steps)} reveal steps (announcement too short)")

        # The classifier is the slowest step, so it runs after every cheaper reason to skip. When the
        # document states its bad news in plain words (a headline such as "X cuts 400 jobs"), the
        # model reads those plain sentences, which it understands far better than the euphemism, and
        # the answer is one of the meanings they state.
        context = " ".join(sentences[max(0, lo - CONTEXT) : hi + CONTEXT + 1])
        stated: list[str] = []
        rules = plain_rules(doc)
        if topics.states_bad_news(doc.title, [*doc.paragraphs, *doc.context], **rules):
            plain_facts = " ".join(topics.plain_sentences([doc.title, *doc.paragraphs, *doc.context], **rules))
            stated = topics.stated(f"{doc.title} {plain_facts}", rules.get("ignore", ()))
        read = f"{doc.title}. {plain_facts}" if stated else f"{doc.title}. {context}"
        shown = " ".join([doc.title, *doc.paragraphs, *(sentences[i] for i in range(*widest(windows)))])
        if reason := classify.tragedy(self.classifier, read, shown):
            raise Skip(f"possible tragedy: {reason}")
        try:
            meaning = classify.choose_meaning(self.classifier, read if stated else context, doc.url + quote, stated)
        except classify.NotBadNews as reason:
            raise Skip(str(reason)) from None
        minimum = classify.MIN_CONFIDENCE_IN_FILINGS if doc.source == "edgar" else classify.MIN_CONFIDENCE
        if meaning.confidence < minimum:
            raise Skip(f"unclear meaning: {meaning.label} at only {meaning.confidence:.2f}")

        nearby = " ".join(sentences[max(0, lo - 8) : hi + 9])
        puzzle = {
            "quote": quote,
            "revealSteps": steps,
            "meaningOptions": meaning.options,
            "correctMeaning": meaning.correct,
            "meaningExplained": explain.explain(meaning.label, quote, nearby),
            "companyId": company["id"],
            "date": doc.date,
            "sourceUrl": doc.url,
            "sourceTitle": doc.title,
            "verified": False,
        }
        if found := problems(puzzle, company):
            raise Skip("; ".join(found))
        notes = []
        if doc.kind == "news":
            notes.append("from a news article: check the quote is the company's words")
        if from_article:
            notes.append("the reveal steps are the article's words around the quote: check they fit the content guide")
        if quote[:1].islower():
            notes.append("part of a longer statement: check the cut keeps its meaning")
        if brand.review and new_company:
            notes.append(f"company facts to check (brands.toml): {brand.review}")
        return Built(puzzle, company, new_company, meaning, pick.phrases, pick.score, facts, stated, notes)


def widest(windows: list[tuple[int, int]]) -> tuple[int, int]:
    """The sentence range (end exclusive) of the last, widest reveal step."""
    lo, hi = windows[-1]
    return lo, hi + 1
