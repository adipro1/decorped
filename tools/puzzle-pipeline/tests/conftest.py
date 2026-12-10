"""Shared fixtures. All companies and texts here are fictional (never real company quotes)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from puzzle_pipeline.config import Brand
from puzzle_pipeline.documents import Document

BRAND = Brand(
    name="Example Corp A",
    industry="tech",
    ticker="EXA",
    aliases=("ExA",),
    products=("Gizmo Pro",),
    country="US",
    founded=1998,
    employees_band=3,
)

PARAGRAPHS = [
    "Example Corp A today shared an update on its plans for the coming year.",
    "The Gizmo Pro team has delivered great results for our customers. "
    "As part of our efforts to streamline the organization, we have made the difficult decision to "
    "realign our teams around our core priorities. "
    "We are deeply grateful to the impacted team members for everything they have built. "
    "About 1,200 employees, roughly 10% of our global workforce, are affected by the changes.",
    "ExA will share more details with its investors next month. "
    "Example Corp A (NASDAQ: EXA) builds tools for small businesses.",
]


class FakeClassifier:
    """Scores labels by keywords, so tests need no model download."""

    def __init__(self, bad_news: bool = True, tragedy: float = 0.0):
        self.bad_news, self.tragedy = bad_news, tragedy

    def preload(self) -> None:
        pass

    def __call__(self, text: str, labels: list[str], multi_label: bool) -> dict[str, float]:
        if multi_label:  # the tragedy check
            return {label: self.tragedy for label in labels}
        scores = {label: 0.01 * (i + 1) for i, label in enumerate(reversed(labels))}
        if not self.bad_news:
            scores[labels[-1]] = 0.9  # the "not bad news" description is always last
        else:
            topic = "is shutting down" if "shut down" in text else "cutting jobs"
            scores[next(label for label in labels if topic in label)] = 0.8
        return scores


@pytest.fixture
def document() -> Document:
    return Document(
        brand=BRAND,
        url="https://example.com/news/update",
        title="An update from Example Corp A",
        date="2026-01-15",
        paragraphs=list(PARAGRAPHS),
        kind="official",
        source="url",
    )


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """A repository checkout with empty content files and the real types.ts."""
    (tmp_path / "content").mkdir()
    (tmp_path / "content" / "puzzles.json").write_text("[]\n")
    (tmp_path / "content" / "companies.json").write_text("[]\n")
    real_types = Path(__file__).resolve().parents[3] / "src" / "shared" / "types.ts"
    (tmp_path / "src" / "shared").mkdir(parents=True)
    (tmp_path / "src" / "shared" / "types.ts").write_text(real_types.read_text())
    return tmp_path


def read(path: Path) -> list[dict]:
    return json.loads(path.read_text())
