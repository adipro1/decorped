"""Scores sentences for corporate euphemism and picks the quote: the most euphemistic one or two sentences."""
from __future__ import annotations

import re
from dataclasses import dataclass

from puzzle_pipeline import topics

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
    r"(?:difficult|tough|hard|hardest|painful)(?: kind of| set of)? decisions?": 4,
    r"made the decision": 2,
    r"part(?:ing)? ways": 4,
    r"say(?:ing)? goodbye": 4,
    r"farewell": 3,
    r"departing (?:colleagues|employees|team members|teammates|staff)": 4,
    r"(?:colleagues|employees|team members|teammates|those) (?:who are )?leaving": 3,
    r"fewer (?:colleagues|roles|people|positions|locations)": 3,
    r"(?:roles?|positions?|jobs?) (?:is|are|will be|were|have been) (?:affected|impacted|eliminated)": 3,
    r"eliminat\w* (?:\w+ )?(?:roles|positions)": 3,
    r"organi[sz]ational (?:changes|update)": 3,
    r"chang\w* (?:how|the way) we (?:work|organi[sz]e|operate)": 3,
    r"(?:better )?align\w* (?:our |the |its )?(?:operations|organi[sz]ation|resources|teams|business|costs?)": 3,
    r"concentrat\w* (?:our )?(?:talent|teams|resources|investment|efforts)": 3,
    r"sunset": 4,
    r"phas(?:e|ing) out": 3,
    r"end of (?:service|support)": 3,
    r"thank you for (?:playing|your support|being part)": 3,
    r"(?:servers|service) will (?:go offline|be shut|be turned off)": 2,
    r"retir\w* (?:the|this|our) (?:app|feature|product|service|game)": 3,
    r"wind(?:ing)? down": 3,
    r"evolv": 2,
    r"pricing (?:changes|update|adjustment)": 3,
    r"price adjustment": 3,
    r"new pric": 2,
    r"reflect\w* (?:rising|increased|higher) costs": 3,
    r"rising costs": 2,
    r"new (?:pack )?size": 3,
    r"(?:updated|new) (?:recipe|formula|packaging)": 2,
    r"adjust\w* (?:our )?pric": 3,
    r"updat\w* (?:our )?pric": 3,
    r"unauthori[sz]ed (?:access|third part)": 3,
    r"security incident": 3,
    r"cybersecurity incident": 3,
    r"unauthori[sz]ed (?:party|actor|individual)": 3,
    r"suspicious activity": 3,
    r"abundance of caution": 3,
    r"(?:may have been|was|were) (?:accessed|exposed)": 2,
    r"(?:need|needs|take|takes|taking) (?:a (?:little|bit) )?more time": 3,
    r"new (?:release|launch) (?:date|window)": 3,
    r"(?:move|moving|shift\w*) (?:the |its |our )?(?:release|launch)": 3,
    r"step(?:ping)? down": 3,
    r"step(?:ping)? back": 3,
    r"succession": 2,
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
    r"strategic (?:review|alternatives|shift|priorities|options)": 3,
    r"explor\w* (?:strategic|options|a (?:potential )?sale)": 3,
    r"divest": 2,
    r"softer|softness": 2,
    r"below (?:our )?expectations": 2,
    r"moderat\w* (?:demand|growth)": 3,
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
    r"disciplin": 2,
    r"not a reflection": 3,
    r"(?:organi[sz]ational )?layers": 2,
    r"right people in the right": 3,
    r"skills we need": 2,
    r"smaller footprint": 4,
    r"footprint": 2,
    r"opportunit": 1,
    # Vaguer talk around bad news: steps, costs, constraints, incidents and improvements.
    r"(?:these|necessary|difficult|important|decisive) steps": 2,
    r"changes like these": 3,
    r"not easy": 2,
    r"mov\w* faster": 2,
    r"adapt": 1,
    r"more (?:focused|efficient|competitive|capable|agile|sustainable)": 2,
    r"continual\w* assess": 3,
    r"assess\w* (?:our|the)": 2,
    r"priorities and resources": 3,
    r"appropriately": 2,
    r"(?:personnel|labou?r|operating) costs": 3,
    r"cost gap": 3,
    r"competitive": 1,
    r"lessons": 2,
    r"(?:this|the) incident": 2,
    r"supply constraints": 3,
    r"constraint": 2,
    r"impacts? (?:on )?our ability": 3,
    r"(?:timeline|schedule) adjustments": 3,
    r"adjustments": 2,
    r"unavailable": 2,
    r"unexpected": 1,
    r"improvements": 1,
    r"(?:won't|will not) be ready": 3,
    r"(?:smart|better|seamless|unified|simpler|streamlined) (?:\w+ )?experience": 2,
    r"more capable": 1,
    r"career (?:change|paths?|transition)": 3,
    r"voluntary": 2,
    r"groundwork": 2,
    r"remain committed": 2,
    r"deliberate": 1,
    r"evaluat\w* (?:our|the)": 2,
    r"review\w* (?:what happened|the allegations|our options)": 2,
    r"reshap|rebalanc|repositi": 3,
    r"pivot": 2,
}
# Plain words that say the bad news directly; a sentence using them is not a euphemism. topics.PLAIN
# holds the plain words of each meaning; these are the few that belong to none.
BLUNT = re.compile(r"\b(fir(?:e|ed|ing) (?:\w+ )?(?:employees|staff|workers|people)|sack\w*)\b", re.I)
# Legal and formatting boilerplate that never makes a good quote.
BOILERPLATE = re.compile(
    r"forward-looking|safe harbor|Securities Exchange Act|Securities Act|pursuant to|Form 8-K|Form 6-K|"
    r"incorporated (?:herein )?by reference|Item \d\.\d\d|Exhibit|http|www\.|@|©|\bGAAP\b|"
    r"risk factors|annual report on form|undertakes no obligation|such statements|could cause|risk of|"
    r"tax (?:expenses?|benefits?|adjustments|rates?)|"
    # accounting footnotes of earnings releases: a list of charges is not an announcement
    r"stock-based compensation|impairment|depreciation|amortization|per share|EBITDA|basis points|"
    r"discontinued operations|net income|operating income|consolidated|"
    r"expenses related to|pre-tax charges?|(?:restructuring|severance)[- ]related (?:charges|costs|expenses)|"
    # the standard wording around earnings figures: risk-factor bullets and the definitions of
    # adjusted measures, which every company's release repeats
    r"[•●▪◦]|\bexcluding\b|non-recurring|management believes|our ability to|"
    r"(?:useful|helpful|meaningful) (?:to|for) (?:investors|evaluat\w*|understand\w*)|"
    r"organic (?:revenue|sales|growth)|adjusted (?:\w+ )?(?:income|margin|earnings|results|revenue)",
    re.I,
)
# Each match runs on to the end of its word, so reports show "streamline", not the stem "streamlin".
_PATTERNS = [(re.compile(r"\b" + p + r"[\w-]*", re.I), w) for p, w in LEXICON.items()]

MIN_WORDS, MAX_WORDS, MAX_QUOTE_WORDS = 8, 45, 60
# The score a quote's sentence needs. In a document that states bad news in plain words (a headline
# such as "X cuts 400 jobs", see topics.states_bad_news) a milder euphemism is enough, since it most likely
# softens that news; elsewhere, in the many product and marketing posts, a sentence needs more
# softening phrases to count.
MIN_SCORE = 4.0
MIN_SCORE_IN_BAD_NEWS = 3.0


def could_score(text: str, needed: float = MIN_SCORE) -> bool:
    """False when no sentence of `text` can reach `needed`: the weights of every LEXICON phrase found
    anywhere in it add up to less. A sentence's score never exceeds that sum, so this cheap check can
    skip a document before it is split into sentences."""
    return sum(w for p, w in _PATTERNS if p.search(text)) >= needed


@dataclass(frozen=True)
class Scored:
    score: float
    phrases: tuple[str, ...]


def score(sentence: str, fragments: bool = False) -> Scored:
    """Euphemism score of one sentence; 0 when it is too short, too long, boilerplate or blunt. A
    sentence that starts in lower case is a fragment of a longer one: it scores only with `fragments`
    (news articles often quote a statement in part)."""
    words = len(sentence.split())
    if not (MIN_WORDS <= words <= MAX_WORDS) or BOILERPLATE.search(sentence):
        return Scored(0.0, ())
    if BLUNT.search(sentence) or topics.blunt(sentence):
        return Scored(0.0, ())
    if (sentence.lstrip("“\"'‘")[:1].islower() and not fragments) or sentence.endswith(":"):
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


def ends_sentence(text: str) -> bool:
    """`text` ends with end punctuation, perhaps followed by a closing quotation mark or bracket."""
    return text.rstrip("”\"’')")[-1:] in ".!?"


def pick_quote(sentences: list[str], forbidden, needed: float = MIN_SCORE, fragments: bool = False) -> Pick | None:
    """The best quote: one sentence scoring at least `needed` (see build.needed), joined with the
    sentence before or after it when that neighbour also scores, the first of the two ends a sentence
    (two quoted fragments are not one statement) and the pair stays within MAX_QUOTE_WORDS.
    `fragments` lets sentences that start in lower case score (see `score`).

    `forbidden(text)` returns True for text that must not be in a quote (company names, people,
    products), since a quote cannot be masked.
    """
    scored = [score(s, fragments) for s in sentences]
    allowed: dict[int, bool] = {}

    def ok(i: int) -> bool:
        if i not in allowed:
            allowed[i] = not forbidden(sentences[i])
        return allowed[i]

    def joins(i: int, j: int) -> bool:
        """Sentence j can join sentence i's quote."""
        if not 0 <= j < len(sentences) or scored[j].score < 2 or not ends_sentence(sentences[min(i, j)]):
            return False
        if sentences[max(i, j)].lstrip("“\"'‘")[:1].islower():  # a fragment never continues a quote
            return False
        return len(sentences[i].split()) + len(sentences[j].split()) <= MAX_QUOTE_WORDS and ok(j)

    best: Pick | None = None
    for i in range(len(sentences)):
        if scored[i].score < needed or not ok(i):
            continue
        picks = [Pick(i, i, scored[i].score, scored[i].phrases)]
        for lo, hi in ((i - 1, i), (i, i + 1)):
            other = lo if lo != i else hi
            if joins(i, other):
                picks.append(Pick(lo, hi, scored[lo].score + scored[hi].score, scored[lo].phrases + scored[hi].phrases))
        pick = max(picks, key=lambda p: p.score)
        if best is None or pick.score > best.score:
            best = pick
    return best
