"""Replaces company names with [COMPANY] and product names with [PRODUCT] in reveal steps."""
from __future__ import annotations

import re

from puzzle_pipeline.documents import nlp

COMPANY, PRODUCT = "[COMPANY]", "[PRODUCT]"
EXCHANGE_TICKER = r"\b((?:NYSE|NASDAQ|Nasdaq|NasdaqGS|TSX|LSE)(?: American)?\s*:\s*){ticker}\b"
# Named-entity labels treated as product names (games and shows are often WORK_OF_ART).
PRODUCT_LABELS = {"PRODUCT", "WORK_OF_ART"}
ORG_STOPLIST = {"sec", "securities and exchange commission", "nasdaq", "nyse", "board", "the board"}


def name_pattern(name: str, case_sensitive: bool) -> re.Pattern[str]:
    """Matches `name` as whole words, allowing any punctuation or spacing between its words."""
    words = [re.escape(w) for w in re.findall(r"[\w'’+]+", name)]
    if not words:
        return re.compile(r"(?!x)x")
    body = r"[\s\-‐‑–.,&]*".join(words)
    return re.compile(rf"(?<![\w]){body}(?![\w])", 0 if case_sensitive else re.I)


class Masker:
    """Masks one company's names and products. Company names are matched case-insensitively, the
    way scripts/content-rules.ts checks them; product names only with their exact case, because many
    are ordinary words ("Switch", "Max")."""

    def __init__(self, company_names: list[str], product_names: list[str], ticker: str | None):
        self.company = [name_pattern(n, False) for n in sorted(set(company_names), key=len, reverse=True)]
        self.products = [
            name_pattern(n, True)
            for n in sorted(set(product_names) - set(company_names), key=len, reverse=True)
            if len(n) >= 2
        ]
        self.ticker = re.compile(EXCHANGE_TICKER.format(ticker=re.escape(ticker))) if ticker else None
        self.company_words = {w.casefold() for n in company_names for w in re.findall(r"\w+", n)}

    def is_company(self, org: str) -> bool:
        words = {w.casefold() for w in re.findall(r"\w+", org)} - {"inc", "corp", "co", "ltd", "the", "plc"}
        return bool(words) and words <= self.company_words

    def mask(self, text: str) -> str:
        if self.ticker:
            text = self.ticker.sub(lambda m: m.group(1) + COMPANY, text)
        for pattern in self.company:
            text = pattern.sub(COMPANY, text)
        for pattern in self.products:
            text = pattern.sub(PRODUCT, text)
        # Names the lists miss: spaCy entities that look like this company or like a product.
        replacements = []
        for ent in nlp()(text).ents:
            if "[" in ent.text or ent.text.casefold() in ORG_STOPLIST:
                continue
            if ent.label_ == "ORG" and self.is_company(ent.text):
                replacements.append((ent.start_char, ent.end_char, COMPANY))
            elif ent.label_ in PRODUCT_LABELS and any(c.isupper() for c in ent.text):
                replacements.append((ent.start_char, ent.end_char, PRODUCT))
        for start, end, token in reversed(replacements):
            text = text[:start] + token + text[end:]
        return text
