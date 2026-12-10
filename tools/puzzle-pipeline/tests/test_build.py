import pytest

from puzzle_pipeline.build import Builder, Skip, reveal_windows
from puzzle_pipeline.content import Content
from puzzle_pipeline.documents import mentions
from puzzle_pipeline.euphemism import Pick

from conftest import FakeClassifier


def builder(repo, **kwargs) -> Builder:
    return Builder(Content(repo), FakeClassifier(**kwargs), use_wikidata=False)


def test_builds_a_complete_puzzle(repo, document):
    built = builder(repo).build(document)
    p = built.puzzle
    assert "streamline the organization" in p["quote"]
    assert p["meaningOptions"][p["correctMeaning"]] == "Layoffs"
    assert len(set(p["meaningOptions"])) == 4
    assert p["meaningExplained"] == "The company cut about 1,200 jobs, roughly 10% of its staff."
    assert p["verified"] is False
    assert p["companyId"] == "example-corp-a"
    assert built.new_company and built.company["employeesBand"] == 3


def test_reveal_steps_grow_and_hide_names(repo, document):
    steps = builder(repo).build(document).puzzle["revealSteps"]
    assert len(steps) >= 3
    assert all(len(a) < len(b) for a, b in zip(steps, steps[1:]))
    for step in steps:
        assert not mentions(step, "Example Corp A") and not mentions(step, "ExA")
    assert any("[PRODUCT]" in s for s in steps) and any("[COMPANY]" in s for s in steps)


def test_quote_comes_from_the_source_unchanged(repo, document):
    quote = builder(repo).build(document).puzzle["quote"]
    assert quote in " ".join(document.paragraphs)


def test_skips_good_news(repo, document):
    with pytest.raises(Skip, match="not bad news"):
        builder(repo, bad_news=False).build(document)


def test_skips_tragedies(repo, document):
    with pytest.raises(Skip, match="tragedy"):
        builder(repo, tragedy=0.9).build(document)
    document.paragraphs[-1] = "Example Corp A mourns a colleague who died last week."
    document.sentences = []
    with pytest.raises(Skip, match="died"):
        builder(repo).build(document)


def test_skips_documents_without_euphemism_before_classifying(repo, document):
    class Untouchable:
        def __call__(self, *args, **kwargs):
            raise AssertionError("the classifier must not run")

    document.paragraphs = ["Example Corp A launched two new apps for its customers today."]
    b = Builder(Content(repo), Untouchable(), use_wikidata=False)
    with pytest.raises(Skip, match="no euphemistic sentence"):
        b.build(document)
    assert document.sentences == []  # skipped before spaCy split the text


def test_skips_used_sources(repo, document):
    b = builder(repo)
    b.content.add_puzzle(b.build(document).puzzle)
    with pytest.raises(Skip, match="already used or proposed"):
        b.build(document)


def test_reveal_windows_alternate_sides():
    assert reveal_windows(Pick(2, 2, 5, ()), 6) == [(2, 3), (1, 3), (1, 4), (0, 4), (0, 5)]
    assert reveal_windows(Pick(0, 0, 5, ()), 2) == [(0, 1)]


def test_reveal_windows_take_the_other_side_when_a_sentence_is_too_long():
    # Sentence 3 is too long to add, so every step grows backwards instead of stopping.
    fits = lambda lo, hi: hi < 3  # noqa: E731
    assert reveal_windows(Pick(2, 2, 5, ()), 6, fits) == [(1, 2), (0, 2)]


def test_skipped_documents_never_cost_a_wikidata_lookup(repo, document, monkeypatch):
    from puzzle_pipeline import wikidata

    monkeypatch.setattr(wikidata, "facts_for", lambda brand: (_ for _ in ()).throw(AssertionError("looked up")))
    document.paragraphs = ["Example Corp A launched two new apps for its customers today."]
    b = Builder(Content(repo), FakeClassifier(), use_wikidata=True)
    with pytest.raises(Skip):
        b.prepare(document)


def test_a_failed_wikidata_lookup_is_not_reported_as_missing_facts(repo, document, monkeypatch):
    from dataclasses import replace

    from puzzle_pipeline import wikidata

    def timeout(brand):
        raise TimeoutError("no answer")

    monkeypatch.setattr(wikidata, "facts_for", timeout)
    document.brand = replace(document.brand, country=None)
    b = Builder(Content(repo), FakeClassifier(), use_wikidata=True)
    with pytest.raises(Skip, match="the Wikidata lookup failed"):
        b.build(document)
