"""Turns one announcement into a puzzle: quote, reveal steps, meaning options, explanation, company."""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Iterable

from puzzle_pipeline import classify, explain, http, wikidata
from puzzle_pipeline.config import Brand
from puzzle_pipeline.content import Content, problems, slug
from puzzle_pipeline.documents import Document, mentions, nlp, split_sentences
from puzzle_pipeline.euphemism import Pick, could_score, min_score, pick_quote, trim_quote_marks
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
    notes: list[str] = field(default_factory=list)


class Skip(Exception):
    """An announcement that cannot become a puzzle; the message is the reason."""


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
                f"can try again, or add {', '.join(missing)} in brands.toml"
            )
        if missing:
            raise Skip(f"{brand.name}: Wikidata has no {', '.join(missing)} (add it in brands.toml)")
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

        pick = pick_quote(doc.sentences, forbidden, min_score(f"{doc.title} {' '.join(doc.paragraphs)}"))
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
        if not could_score(f"{doc.title} {' '.join(doc.paragraphs)}"):
            raise Skip("no euphemistic sentence")
        doc.sentences = doc.sentences or split_sentences(doc.paragraphs)
        known = self.content.company_for(doc.brand)
        self._pick(doc, [*doc.brand.names, *(known["aliases"] if known else [])], list(doc.brand.products))

    def build(self, doc: Document) -> Built:
        # Repeats prepare() so build() also works alone (from-url, tests); after build_all's own
        # prepare pass the sentences are already split, so only the quick checks run again.
        self.prepare(doc)
        brand = doc.brand
        sentences = doc.sentences
        facts = self.facts(brand)
        company, new_company = self.company(brand, facts)
        company_names = [company["name"], *company["aliases"], *brand.names]
        product_names = [*brand.products, *(facts.related_names if facts else [])]
        pick = self._pick(doc, company_names, product_names)
        quote = trim_quote_marks(" ".join(sentences[pick.start : pick.end + 1]))
        if self.content.has_quote(quote):
            raise Skip("quote already in puzzles.json")

        masker = Masker(company_names, product_names, brand.ticker)
        masked: dict[int, str] = {}

        def step_text(lo: int, hi: int) -> str:
            for i in range(lo, hi + 1):
                if i not in masked:
                    masked[i] = masker.mask(sentences[i])
            return " ".join(masked[i] for i in range(lo, hi + 1))

        def fits(lo: int, hi: int) -> bool:
            return len(step_text(lo, hi).split()) <= MAX_STEP_WORDS

        steps = [step_text(lo, hi) for lo, hi in reveal_windows(pick, len(sentences), fits)]
        if len(steps) < MIN_STEPS:
            raise Skip(f"only {len(steps)} reveal steps (announcement too short)")

        # The classifier is the slowest step, so it runs after every cheaper reason to skip.
        context = " ".join(sentences[max(0, pick.start - CONTEXT) : pick.end + CONTEXT + 1])
        if reason := classify.tragedy(
            self.classifier, f"{doc.title}. {context}", f"{doc.title}. {' '.join(doc.paragraphs)}"
        ):
            raise Skip(f"possible tragedy: {reason}")
        try:
            meaning = classify.choose_meaning(self.classifier, context, seed=doc.url + quote)
        except classify.NotBadNews as reason:
            raise Skip(str(reason)) from None


        nearby = " ".join(sentences[max(0, pick.start - 8) : pick.end + 9])
        puzzle = {
            "quote": quote,
            "revealSteps": steps,
            "meaningOptions": meaning.options,
            "correctMeaning": meaning.correct,
            "meaningExplained": explain.explain(meaning.label, nearby),
            "companyId": company["id"],
            "date": doc.date,
            "sourceUrl": doc.url,
            "sourceTitle": doc.title,
            "verified": False,
        }
        if found := problems(puzzle, company):
            raise Skip("; ".join(found))
        notes = []
        if meaning.confidence < classify.MIN_CONFIDENCE:
            notes.append(f"low classifier confidence ({meaning.confidence:.2f}): check the meaning")
        if doc.kind == "news":
            notes.append("from a news article: check the quote is the company's words")
        return Built(puzzle, company, new_company, meaning, pick.phrases, pick.score, facts, notes)
