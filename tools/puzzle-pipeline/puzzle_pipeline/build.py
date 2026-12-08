"""Turns one announcement into a puzzle: quote, reveal steps, meaning options, explanation, company."""
from __future__ import annotations

import logging
from dataclasses import dataclass, field

from puzzle_pipeline import classify, explain, wikidata
from puzzle_pipeline.config import Brand
from puzzle_pipeline.content import Content, problems, slug
from puzzle_pipeline.documents import Document, mentions, nlp, split_sentences
from puzzle_pipeline.euphemism import Pick, pick_quote, trim_quote_marks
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


def reveal_windows(pick: Pick, count: int) -> list[tuple[int, int]]:
    """Sentence ranges for the reveal steps: the quote plus one more neighbouring sentence each step,
    alternating after and before it."""
    lo, hi = pick.start, pick.end
    windows = []
    after = True
    while len(windows) < MAX_STEPS:
        if after and hi + 1 < count:
            hi += 1
        elif lo > 0:
            lo -= 1
        elif hi + 1 < count:
            hi += 1
        else:
            break
        windows.append((lo, hi))
        after = not after
    return windows


class Builder:
    def __init__(self, content: Content, classifier: classify.Classifier, use_wikidata: bool = True):
        self.content = content
        self.classifier = classifier
        self.use_wikidata = use_wikidata
        self._facts: dict[str, wikidata.Facts | None] = {}

    def facts(self, brand: Brand) -> wikidata.Facts | None:
        if not self.use_wikidata:
            return None
        if brand.name not in self._facts:
            try:
                self._facts[brand.name] = wikidata.facts_for(brand)
            except Exception as error:
                log.warning("Wikidata lookup for %s failed: %s", brand.name, error)
                self._facts[brand.name] = None
        return self._facts[brand.name]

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

    def build(self, doc: Document) -> Built:
        if self.content.has_source(doc.url):
            raise Skip("already used or proposed")
        brand = doc.brand
        doc.sentences = doc.sentences or split_sentences(doc.paragraphs)
        sentences = doc.sentences
        facts = self.facts(brand)
        company, new_company = self.company(brand, facts)
        company_names = [company["name"], *company["aliases"], *brand.names]
        product_names = [*brand.products, *(facts.related_names if facts else [])]
        products = [name_pattern(n, True) for n in product_names if len(n) >= 3]

        def forbidden(text: str) -> bool:
            if any(mentions(text, n) for n in company_names) or any(p.search(text) for p in products):
                return True
            return any(e.label_ in QUOTE_ENTITIES for e in nlp()(text).ents)

        pick = pick_quote(sentences, forbidden)
        if pick is None:
            raise Skip("no euphemistic sentence")
        quote = trim_quote_marks(" ".join(sentences[pick.start : pick.end + 1]))
        if self.content.has_quote(quote):
            raise Skip("quote already in puzzles.json")

        context = " ".join(sentences[max(0, pick.start - CONTEXT) : pick.end + CONTEXT + 1])
        if reason := classify.tragedy(
            self.classifier, f"{doc.title}. {context}", f"{doc.title}. {' '.join(doc.paragraphs)}"
        ):
            raise Skip(f"possible tragedy: {reason}")
        try:
            meaning = classify.choose_meaning(self.classifier, context, seed=doc.url + quote)
        except classify.NotBadNews as reason:
            raise Skip(str(reason)) from None

        masker = Masker(company_names, product_names, brand.ticker)
        masked = {}
        steps = []
        for lo, hi in reveal_windows(pick, len(sentences)):
            for i in range(lo, hi + 1):
                if i not in masked:
                    masked[i] = masker.mask(sentences[i])
            step = " ".join(masked[i] for i in range(lo, hi + 1))
            if len(step.split()) > MAX_STEP_WORDS:
                break
            steps.append(step)
        if len(steps) < MIN_STEPS:
            raise Skip(f"only {len(steps)} reveal steps (announcement too short)")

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
