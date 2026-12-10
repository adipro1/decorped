"""Announcement documents: the text the pipeline reads, split into exact paragraphs and sentences."""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from functools import cache

from bs4 import BeautifulSoup

from puzzle_pipeline.config import Brand


@dataclass
class Document:
    """One announcement. `paragraphs` hold the company's own words, whitespace collapsed. For a news
    article `context` holds the whole article: the facts it states in plain words, and the sentences
    around a quote that its reveal steps show."""

    brand: Brand
    url: str
    title: str
    date: str  # YYYY-MM-DD
    paragraphs: list[str]
    kind: str  # "official" (newsroom post, SEC filing or its exhibit) or "news" (outlet quoting the company)
    source: str  # "edgar", "rss", "news" or "url"
    context: list[str] = field(default_factory=list)
    sentences: list[str] = field(default_factory=list)


@cache
def nlp():
    """The spaCy English pipeline (sentence splitter and named-entity recognizer), loaded once."""
    import spacy

    return spacy.load("en_core_web_sm")


def clean(text: str) -> str:
    """Collapses runs of whitespace (line wrapping in the HTML) into single spaces; changes no words."""
    text = text.replace(" ", " ").replace("​", "")
    return re.sub(r"\s+", " ", text).strip()


def letters_ratio(text: str) -> float:
    return sum(c.isalpha() for c in text) / max(len(text), 1)


def html_to_paragraphs(html: str) -> list[str]:
    """Main text of a web page or filing as paragraphs. Tables, menus and footers are dropped."""
    import trafilatura

    text = trafilatura.extract(html, include_tables=False, include_comments=False, favor_precision=True)
    if text:
        raw = text.split("\n")
    else:
        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["script", "style", "table", "nav", "footer", "header"]):
            tag.decompose()
        raw = [p.get_text(" ") for p in soup.find_all(["p", "div", "li"]) if not p.find(["p", "div"])]
    paragraphs = []
    for p in raw:
        p = clean(p)
        if len(p.split()) >= 4 and letters_ratio(p) > 0.6 and p not in paragraphs:
            paragraphs.append(p)
    return paragraphs


def split_sentences(paragraphs: list[str]) -> list[str]:
    """Sentences in reading order. A sentence never spans two paragraphs."""
    sentences = []
    for doc in nlp().pipe(paragraphs):
        for sent in doc.sents:
            text = sent.text.strip()
            if text:
                sentences.append(text)
    return sentences


def plain(text: str) -> str:
    """Python port of plain() in scripts/content-rules.ts: lowercase, accent-free, punctuation as spaces."""
    text = unicodedata.normalize("NFD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = "".join(c if c.isalnum() else " " for c in text.lower())
    return f" {' '.join(text.split())} "


def mentions(text: str, name: str) -> bool:
    """Port of mentions() in scripts/content-rules.ts: `name` appears in `text` as whole word(s)."""
    n = plain(name).strip()
    return n != "" and f" {n} " in plain(text)
