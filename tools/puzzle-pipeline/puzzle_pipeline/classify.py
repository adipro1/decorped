"""Zero-shot meaning classification: the right plain-English meaning, three plausible wrong ones,
and a check for tragedies the game must not joke about."""
from __future__ import annotations

import hashlib
import re
import threading
from dataclasses import dataclass
from typing import Protocol

from puzzle_pipeline.content import MEANING_OPTION_COUNT
from puzzle_pipeline.euphemism import BOILERPLATE

DEFAULT_MODEL = "MoritzLaurer/deberta-v3-large-zeroshot-v2.0"

# Answer option shown to players -> description the classifier compares the text with.
MEANINGS: dict[str, str] = {
    "Layoffs": "the company is firing employees or cutting jobs",
    "Price increase": "prices are going up for customers",
    "Product cancelled": "a product is being cancelled or discontinued",
    "Service shutting down": "an app, game or online service is shutting down",
    "Data breach": "hackers got access to customer data",
    "Launch delayed": "a product launch is being delayed",
    "CEO leaving": "a boss or top executive is leaving the company",
    "Closing locations": "stores, factories, offices or other locations are closing",
    "Profits falling": "the company is making less money than expected",
    "Feature removed": "a feature is being removed from a product",
    "Company being sold": "the company or part of it is being sold",
    "Smaller for same price": "products are getting smaller or worse for the same price",
    "Event cancelled": "an event, show or festival is being cancelled",
    "Service outage": "an app or online service stopped working for many people",
}
# Not an answer option: when this wins, the announcement is not bad news and is skipped.
NOT_BAD_NEWS = "nothing bad is happening; it is good news or a normal update"
HYPOTHESIS = "This announcement means that {}."
TRAGEDIES = [
    "someone died",
    "an accident or injury",
    "violence or a shooting",
    "a natural disaster",
]
TRAGEDY_WORDS = re.compile(
    r"\b(died|death|deaths|dead|killed|fatal\w*|injur\w*|shooting|shot|crash\w*|victims?|tragic|tragedy|"
    r"condolences|passed away|suicide|abuse|assault|murder\w*|explosion|wildfire|earthquake|hurricane|"
    r"flood\w*|war|terror\w*|bomb\w*|hostage)\b",
    re.I,
)
# Business and software phrases that use a tragedy word figuratively ("a bidding war", "a shot at
# the title", "the app crashed"). tragedy() removes them before it looks for TRAGEDY_WORDS.
FIGURATIVE = re.compile(
    r"\b(?:(?:bidding|price|pricing|talent|streaming|console|chip|fare|format|browser|cola|"
    r"subscriber|subscription|platform|tariff|trade|patent|ad|culture|ai)[- ]wars?|war room|war chest|"
    r"(?:one|a|another|first|big|long|single) shot|shot at|shot up|shots? (?:of|in the arm)|"
    r"(?:app|apps|kernel|system|software|server|servers|browser|game|program|computer|device|website|"
    r"site|test|stock|market)s? (?:crash\w*)|crash(?:es|ed|ing)? (?:logs?|reports?|course|tests?)|"
    r"crashing (?:proof|bugs?|input|test))",
    re.I,
)
TRAGEDY_THRESHOLD = 0.6
MIN_CONFIDENCE = 0.3  # below this the answer is mostly wrong, so the announcement is skipped
# An SEC filing reports a quarter's results, so it often mentions a closure or a delay in passing, and
# the answer it gets from such a side remark is weak. A real story in a filing (an 8-K about layoffs)
# scores far higher.
MIN_CONFIDENCE_IN_FILINGS = 0.6
# Text and hypothesis pairs the model reads in one pass: every call compares a text with at least
# four labels, and a batch spares the per-pass overhead of reading them one at a time.
BATCH_SIZE = 16


class Classifier(Protocol):
    def __call__(self, text: str, labels: list[str], multi_label: bool) -> dict[str, float]: ...


class ZeroShotClassifier:
    """A Hugging Face zero-shot model (natural-language inference), loaded on first use or, after
    `preload()`, in the background."""

    def __init__(self, model: str = DEFAULT_MODEL):
        self.model = model
        self._pipe = None
        self._lock = threading.Lock()

    def _load(self):
        with self._lock:
            if self._pipe is None:
                import torch
                from transformers import pipeline
                from transformers.utils import logging as hf_logging

                hf_logging.disable_progress_bar()
                # 32-bit floats, not the 16-bit ones the model file stores (which transformers would
                # keep): a CPU without native 16-bit arithmetic, like GitHub's runners, computes in
                # 16 bits about six times slower, with the same answers.
                self._pipe = pipeline("zero-shot-classification", model=self.model, device=-1, dtype=torch.float32)
        return self._pipe

    def preload(self) -> None:
        """Starts loading the model (about a minute, longer on a first download) in a background
        thread, so it is ready when the first announcement needs it. A failure shows on first use."""

        def load():
            try:
                self._load()
            except Exception:  # __call__ loads again and raises the error where it matters
                pass

        threading.Thread(target=load, name="load-classifier", daemon=True).start()

    def __call__(self, text: str, labels: list[str], multi_label: bool) -> dict[str, float]:
        out = self._load()(
            text, labels, multi_label=multi_label, hypothesis_template=HYPOTHESIS, batch_size=BATCH_SIZE
        )
        return dict(zip(out["labels"], out["scores"]))


class NotBadNews(Exception):
    """The classifier reads the text as good news or a routine update: nothing to decode."""


@dataclass(frozen=True)
class Meaning:
    options: list[str]
    correct: int
    label: str
    confidence: float
    scores: dict[str, float]


def choose_meaning(classifier: Classifier, text: str, seed: str, stated: list[str] | None = None) -> Meaning:
    """The answer is the meaning the model rates highest, among `stated` when given: the meanings the
    document states in plain words (topics.stated), since the model reads plain facts well but can be
    drawn to a side topic. The other meanings it rates highest, which it nearly chose, are the wrong
    options. `seed` places the answer at a stable, varied position (0–3 with 4
    options). Raises NotBadNews when the model rates NOT_BAD_NEWS above the answer."""
    by_description = classifier(text, [*MEANINGS.values(), NOT_BAD_NEWS], multi_label=False)
    scores = {label: by_description[d] for label, d in MEANINGS.items()}
    ranked = sorted(scores, key=scores.get, reverse=True)
    answer = next((label for label in ranked if label in stated), ranked[0]) if stated else ranked[0]
    if by_description[NOT_BAD_NEWS] > scores[answer]:
        raise NotBadNews(f"not bad news ({by_description[NOT_BAD_NEWS]:.2f})")
    wrong = [label for label in ranked if label != answer][: MEANING_OPTION_COUNT - 1]
    position = int(hashlib.sha256(seed.encode()).hexdigest()[:8], 16) % MEANING_OPTION_COUNT
    options = wrong[:position] + [answer] + wrong[position:]
    return Meaning(options, position, answer, scores[answer], scores)


def without_boilerplate(text: str) -> str:
    """`text` without the sentences that match euphemism.BOILERPLATE."""
    return " ".join(s for s in re.split(r"(?<=[.!?;])\s+", text) if not BOILERPLATE.search(s))


def tragedy(classifier: Classifier, text: str, full_text: str = "") -> str | None:
    """A reason to skip the announcement, or None when it is not about a tragedy. Tragedy words
    anywhere in `full_text` (the whole announcement) are enough, except in FIGURATIVE phrases and in
    the standard wording of filings (euphemism.BOILERPLATE, such as a risk factor that names "war or
    hostility"). The classifier reads `text`."""
    for words in (full_text or text, text):
        if match := TRAGEDY_WORDS.search(FIGURATIVE.sub(" ", without_boilerplate(words))):
            return f'mentions "{match.group(0)}"'
    scores = classifier(text, TRAGEDIES, multi_label=True)
    worst = max(scores, key=scores.get)
    if scores[worst] >= TRAGEDY_THRESHOLD:
        return f'classifier: "{worst}" ({scores[worst]:.2f})'
    return None
