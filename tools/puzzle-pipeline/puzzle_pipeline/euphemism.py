"""Scores sentences for corporate euphemism and picks the quote: the most euphemistic one or two sentences."""
from __future__ import annotations

import re
from dataclasses import dataclass

# Phrases that soften bad news, with weights. Matched case-insensitively at word starts.
LEXICON: dict[str, float] = {
    r"realign": 3,
    r"restructur": 2,
    r"streamlin": 3,
    r"right-?siz": 4,
    r"workforce reduction": 3,
    r"reduction in force": 3,
    r"reduc\w* (?:our |the )?(?:workforce|headcount|team)": 3,
    r"headcount": 2,
    r"difficult decision": 4,
    r"tough decision": 4,
    r"hard decision": 4,
    r"made the decision": 2,
    r"part(?:ing)? ways": 4,
    r"sunset": 4,
    r"wind(?:ing)? down": 3,
    r"evolv": 2,
    r"pricing (?:changes|update|adjustment)": 3,
    r"price adjustment": 3,
    r"adjust\w* (?:our )?pric": 3,
    r"updat\w* (?:our )?pric": 3,
    r"unauthori[sz]ed (?:access|third part)": 3,
    r"security incident": 3,
    r"cybersecurity incident": 3,
    r"step(?:ping)? down": 3,
    r"transition": 2,
    r"new chapter": 3,
    r"pursue other": 3,
    r"next chapter": 3,
    r"prioriti[sz]": 2,
    r"efficienc": 2,
    r"optimi[sz]": 2,
    r"simplif": 2,
    r"reorgani[sz]": 2,
    r"consolidat": 2,
    r"impacted (?:employees|team members|roles)": 4,
    r"affected (?:employees|team members|roles)": 3,
    r"team members": 1,
    r"pause": 2,
    r"discontinu": 2,
    r"no longer (?:be )?(?:available|supported|offer)": 3,
    r"end of life": 2,
    r"journey": 2,
    r"reimagin": 3,
    r"leaner": 3,
    r"agil": 1,
    r"transform": 1,
    r"strategic (?:review|alternatives|shift|priorities)": 3,
    r"reset": 2,
    r"recalibrat": 4,
    r"refocus": 3,
    r"focus(?:ed|ing)? (?:on|our)": 1,
    r"long-term (?:growth|success|health)": 2,
    r"sustainable growth": 2,
    r"better position": 3,
    r"well-positioned": 2,
    r"headwinds": 3,
    r"challenging (?:environment|macro|times)": 2,
    r"macroeconomic": 2,
    r"shift\w* (?:our )?(?:resources|investment)": 3,
    r"moving forward": 1,
    r"invest\w* in (?:the|our) future": 2,
    r"deeply grateful": 2,
    r"thank (?:them|those|everyone)": 2,
    r"new (?:operating )?model": 2,
    r"operating model": 2,
    r"cost (?:discipline|structure)": 3,
    r"smaller footprint": 4,
    r"footprint": 2,
    r"opportunit": 1,
}
# Plain words that say the bad news directly; a sentence using them is not a euphemism.
BLUNT = re.compile(
    r"\b(lay ?offs?|laid off|lay off|fir(?:e|ed|ing)|sack|cut(?:ting)? (?:\d[\d,]* )?jobs|"
    r"job cuts|price (?:increase|hike|rise)s?|rais\w* prices|hack(?:ed|ers)?|clos(?:e|ing) (?:\d+ )?stores)\b",
    re.I,
)
# Legal and formatting boilerplate that never makes a good quote.
BOILERPLATE = re.compile(
    r"forward-looking|safe harbor|Securities Exchange Act|Securities Act|pursuant to|Form 8-K|Form 6-K|"
    r"incorporated (?:herein )?by reference|Item \d\.\d\d|Exhibit|http|www\.|@|©|\bGAAP\b|"
    r"risk factors|annual report on form|undertakes no obligation",
    re.I,
)
# Each match runs on to the end of its word, so reports show "streamline", not the stem "streamlin".
_PATTERNS = [(re.compile(r"\b" + p + r"[\w-]*", re.I), w) for p, w in LEXICON.items()]

MIN_WORDS, MAX_WORDS, MAX_QUOTE_WORDS = 8, 45, 60
MIN_SCORE = 4.0


@dataclass(frozen=True)
class Scored:
    score: float
    phrases: tuple[str, ...]


def score(sentence: str) -> Scored:
    """Euphemism score of one sentence; 0 when it is too short, too long, boilerplate or blunt."""
    words = len(sentence.split())
    if not (MIN_WORDS <= words <= MAX_WORDS) or BOILERPLATE.search(sentence) or BLUNT.search(sentence):
        return Scored(0.0, ())
    if sentence.lstrip("“\"'‘")[:1].islower() or sentence.endswith(":"):
        return Scored(0.0, ())
    found = [(m.group(0), w) for p, w in _PATTERNS if (m := p.search(sentence))]
    total = sum(w for _, w in found)
    digits = sum(c.isdigit() for c in sentence)
    total -= digits * 0.15  # numbers make a sentence concrete, the opposite of a euphemism
    return Scored(round(total, 2), tuple(text for text, _ in found))


OPENING, CLOSING = "“\"‘", "”\"’"


def trim_quote_marks(text: str) -> str:
    """Drops a quotation mark left open or closed at the edge of a cut, e.g. the opening “ of a
    statement whose closing ” falls in a later sentence. Inner words and punctuation stay as they are."""
    curly_open, curly_close, straight = text.count("“"), text.count("”"), text.count('"')
    if text[:1] in OPENING and (curly_open > curly_close or straight % 2):
        text = text[1:]
    if text[-1:] in CLOSING and (text.count("”") > text.count("“") or text.count('"') % 2):
        text = text[:-1]
    return text.strip()


@dataclass(frozen=True)
class Pick:
    start: int  # first sentence index of the quote
    end: int  # last sentence index (inclusive)
    score: float
    phrases: tuple[str, ...]


def pick_quote(sentences: list[str], forbidden) -> Pick | None:
    """The best quote: one sentence, or two neighbours when the second also scores.

    `forbidden(text)` returns True for text that must not be in a quote (company names, people,
    products), since a quote cannot be masked.
    """
    scored = [score(s) for s in sentences]
    best: Pick | None = None
    for i, s in enumerate(sentences):
        if scored[i].score < MIN_SCORE or forbidden(s):
            continue
        pick = Pick(i, i, scored[i].score, scored[i].phrases)
        if i + 1 < len(sentences):
            nxt = scored[i + 1]
            joined_words = len(s.split()) + len(sentences[i + 1].split())
            if nxt.score >= 2 and joined_words <= MAX_QUOTE_WORDS and not forbidden(sentences[i + 1]):
                pick = Pick(i, i + 1, scored[i].score + nxt.score, scored[i].phrases + nxt.phrases)
        if best is None or pick.score > best.score:
            best = pick
    return best
