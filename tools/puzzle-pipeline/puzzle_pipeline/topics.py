"""Bad news in plain words: which meanings a document's headline and text state outright, and which
words a quote must avoid so it does not give its meaning away."""
from __future__ import annotations

import re
from itertools import islice
from typing import Iterable, Iterator

_N = r"(?:\d[\d,.]*|hundreds|thousands|dozens) "  # a count of things
_SOME = r"(?:\w+ ){0,3}"  # up to three words in between

# Meaning label (classify.MEANINGS) -> the plain words that state it. A headline that matches names the
# bad news a document is about; a quote that matches says it too plainly to be a puzzle.
PLAIN: dict[str, str] = {
    "Layoffs": (
        rf"lay ?offs?|laid off|lay(?:s|ing)? off|job cuts?|cut(?:s|ting)? {_SOME}jobs|"
        rf"(?:eliminat\w*|affect\w*|impact\w*) {_SOME}(?:jobs|roles|positions|employees)|workforce reduction|reduction in force|"
        rf"(?:cut\w*|reduc\w*|shrink\w*|trim\w*) (?:its |the |our )?(?:global )?(?:workforce|headcount|staff)|"
        rf"{_N}(?:employees|staffers|workers|jobs|roles|positions|colleagues)|\d+ ?(?:%|percent) of (?:its |our |the )?(?:global )?"
        rf"(?:workforce|staff|employees)|redundanc\w*|severance|termination agreements?|buyouts?"
    ),
    "Price increase": (
        r"price (?:increase|hike|rise)s?|(?:rais\w*|increas\w*|hik\w*) (?:\w+ )?prices?|"
        r"prices? (?:will )?(?:go(?:es|ing)? up|rise|rising|increas\w*)|more expensive|costs? more"
    ),
    "Product cancelled": (
        rf"(?:cancel\w*|scrap\w*|axe[sd]?|axing|discontinu\w*|shelv\w*) {_SOME}"
        rf"(?:game|product|model|console|device|car|vehicle|series|show|project|line|sequel|title|range)s?|"
        r"discontinu\w*"
    ),
    "Service shutting down": (
        r"shut(?:s|ting)? down|shutdown|shutter\w*|sunset\w*|(?:pull\w*|switch\w*) the plug|"
        r"end(?:s|ing)? (?:of )?(?:service|support)|servers? (?:will )?(?:go offline|clos\w*)"
    ),
    "Data breach": (
        r"(?:data|security) breach\w*|breach\w*|hack(?:ed|ers?|s)?|cyber ?attack\w*|ransomware|"
        r"(?:data|information) (?:was |were )?(?:stolen|exposed|leaked)|stole \w+ (?:data|information)"
    ),
    "Launch delayed": r"delay\w*|postpon\w*|push(?:es|ed)? back|(?:won't|will not) (?:launch|ship|release) until",
    "CEO leaving": (
        r"step(?:s|ped|ping)? down|resign\w*|ousted|(?:ceo|chief executive|founder|president|chairman) "
        r"(?:is |to )?(?:leav\w*|exit\w*|depart\w*|quit\w*)|(?:exit|departure) package|"
        r"(?:fire[sd]?|dismiss\w*|replac\w*) (?:its |the )?(?:ceo|chief executive)|interim (?:ceo|chief executive)"
    ),
    "Closing locations": (
        rf"(?:clos\w*|shut\w*) {_SOME}(?:stores|locations|restaurants|offices|plants|factories|factory|"
        rf"studios?|sites|shops|branches|warehouses)|closures?|end\w* {_SOME}production|pull(?:s|ing)? out of|"
        r"pullback"
    ),
    "Profits falling": (
        r"(?:profits?|sales|revenue|earnings) (?:fell|fall\w*|drop\w*|declin\w*|slump\w*|plung\w*|miss\w*)|"
        r"(?:net |quarterly |annual )?loss(?:es)? of|post\w* (?:a )?\S+ loss|profit warning|"
        r"(?:lower\w*|cut\w*|slash\w*) (?:its |the )?(?:\w+ )?(?:outlook|forecast|guidance)"
    ),
    "Feature removed": (
        r"remov\w* (?:the |a |its )?(?:\w+ )?(?:feature|option|ability|button|mode)|"
        r"no longer (?:let|lets|allow|allows|support|supports)|(?:kill\w*|drop\w*) (?:the |a )?feature"
    ),
    "Company being sold": (
        r"(?:to be |being |was |were )(?:sold|acquired)|(?:agree\w*|deal|plans?) to (?:buy|acquire|sell)|"
        r"(?:sell\w*|spin\w* off) (?:its |the )?(?:\w+ )?(?:unit|division|business|stake|brand)|takeover|buyout of"
    ),
    "Smaller for same price": r"shrinkflation|smaller (?:packs?|sizes?|portions?|bags?|bottles?)|fewer (?:chips|pieces)",
    "Event cancelled": (
        rf"(?:cancel\w*|call\w* off|scrap\w*|axe[sd]?) {_SOME}(?:event|festival|fest|showcase|show|"
        rf"conference|tournament|concert|tour|convention|expo)s?|(?:event|festival|fest|showcase|conference|"
        rf"tournament|concert|tour) (?:is |was |has been )?(?:cancel\w*|called off)"
    ),
    "Service outage": r"outages?|(?:went|goes|was|were) down for|service disruption|system failure|(?:widespread|global) disruption",
}
_COMPILED = {label: re.compile(rf"\b(?:{p})\b", re.I) for label, p in PLAIN.items()}


def stated(text: str, ignore: Iterable[str] = ()) -> list[str]:
    """The meaning labels `text` states in plain words, in PLAIN order, leaving out the labels in `ignore`."""
    return [label for label, p in _COMPILED.items() if label not in ignore and p.search(text)]


def blunt(text: str, ignore: Iterable[str] = ()) -> bool:
    """`text` states some bad news in plain words: as a quote it would give its meaning away. Labels in
    `ignore` do not count."""
    return any(p.search(text) for label, p in _COMPILED.items() if label not in ignore)


NEARBY = 3  # plain sentences at most this many sentences apart state one piece of news together


def _candidates(
    texts: list[str], ignore: Iterable[str], skip: re.Pattern[str] | None
) -> Iterator[tuple[int, str]]:
    """The sentences of `texts` that may state facts, with their positions counted across `texts`: at
    most 80 words, not matched by `skip`, and stating some meaning outside `ignore`. Sentences are split
    at end punctuation, which is enough for this and much faster than a full sentence splitter on long
    articles."""
    position = 0
    for text in texts:
        for sentence in re.split(r"(?<=[.!?])\s+", text):
            position += 1
            if len(sentence.split()) <= 80 and not (skip and skip.search(sentence)) and blunt(sentence, ignore):
                yield position, sentence.strip()


def plain_sentences(
    texts: list[str], limit: int = 3, ignore: Iterable[str] = (), skip: re.Pattern[str] | None = None
) -> list[str]:
    """The first `limit` sentences of `texts` that state bad news plainly: the facts a classifier can
    read reliably, unlike the euphemism itself. A sentence counts only through a label outside `ignore`,
    and never when `skip` matches it."""
    return [sentence for _, sentence in islice(_candidates(texts, ignore, skip), limit)]


def states_bad_news(
    title: str, texts: list[str], ignore: Iterable[str] = (), skip: re.Pattern[str] | None = None
) -> bool:
    """The document is about bad news: its title states some plainly, or two sentences of its text do,
    when both state the same meaning or stand at most NEARBY sentences apart. Plain sentences far apart
    about different meanings are side remarks in a long post ("this doesn't imply layoffs" and, pages
    later, "she proposes to delay the launch"), while an announcement repeats its news ("saying goodbye
    to 5% of our workforce", "severance pay") or states it in one place ("we will close 40 stores.
    About 900 employees are affected."). `ignore` and `skip` work as in plain_sentences."""
    if blunt(title, ignore):
        return True
    seen: set[str] = set()
    last = None
    for position, sentence in _candidates(texts, ignore, skip):
        labels = set(stated(sentence, ignore))
        if labels & seen or (last is not None and position - last <= NEARBY):
            return True
        seen |= labels
        last = position
    return False
