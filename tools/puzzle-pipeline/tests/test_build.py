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


def test_a_news_quote_reveals_the_article_around_it(repo, document):
    quote = "As part of our efforts to streamline the organization, we will realign our teams around our core priorities."
    document.kind = "news"
    document.title = "Example Corp A cuts 300 jobs"
    document.paragraphs = [quote]
    document.context = [
        "Example Corp A is cutting about 300 jobs, the company confirmed on Tuesday.",
        "The cuts follow a weak year for the Gizmo Pro.",
        f"“{quote}” a spokesperson said in a statement.",
        "The company did not say which offices are affected.",
        "Example Corp A employs about 3,000 people.",
    ]
    built = builder(repo).build(document)
    steps = built.puzzle["revealSteps"]
    assert built.puzzle["quote"] == quote
    assert len(steps) >= 3 and quote in steps[0]
    assert any("offices are affected" in s for s in steps) and any("weak year" in s for s in steps)
    assert built.stated == ["Layoffs"]
    assert built.puzzle["meaningOptions"][built.puzzle["correctMeaning"]] == "Layoffs"
    assert "from a news article: check the quote is the company's words" in built.notes


def test_a_news_fragment_carries_a_warning(repo, document):
    fragment = "simplify how we work and realign our teams around the products that matter most to our customers"
    document.kind = "news"
    document.title = "Example Corp A to shut down its Gizmo Pro app"
    document.paragraphs = [fragment]
    document.context = [
        "Example Corp A will shut down the Gizmo Pro app next month.",
        f"The company said the change would “{fragment}.”",
        "Users can download their data until March.",
        "The app launched in 2019.",
    ]
    built = builder(repo).build(document)
    assert built.puzzle["quote"] == fragment
    assert "part of a longer statement: check the cut keeps its meaning" in built.notes


def test_a_side_remark_does_not_decide_the_answer(repo, document):
    # A single plain sentence about a delay does not make the announcement about bad news, so the
    # answer is the model's own top meaning, not "Launch delayed".
    document.paragraphs = [
        "Example Corp A today shared an update on its plans for the coming year.",
        "As part of our efforts to streamline the organization, we have made the difficult decision to "
        "realign our teams around our core priorities. "
        "We are deeply grateful to our team members for everything they have built. "
        "A shipping delay last spring did not change our plans.",
        "Example Corp A will share more details with its investors next month.",
    ]
    built = builder(repo).build(document)
    assert built.stated == []
    assert built.meaning.label == "Layoffs"  # the fake classifier rates job cuts highest


def test_documents_about_bad_news_need_a_milder_euphemism(document):
    from puzzle_pipeline.build import needed
    from puzzle_pipeline.euphemism import MIN_SCORE, MIN_SCORE_IN_BAD_NEWS

    assert needed(document) == MIN_SCORE  # one plain sentence ("About 1,200 employees") is not enough
    document.title = "Example Corp A cuts 1,200 jobs"
    assert needed(document) == MIN_SCORE_IN_BAD_NEWS


def test_in_an_sec_filing_only_a_topic_other_than_falling_profits_states_bad_news(document):
    from puzzle_pipeline.build import needed
    from puzzle_pipeline.euphemism import MIN_SCORE, MIN_SCORE_IN_BAD_NEWS

    document.source = "edgar"
    document.paragraphs = [
        "Revenue declined 4% in the quarter. Net income fell to $10 million.",
        "Results exclude severance-related costs of $3 million.",
    ]
    assert needed(document) == MIN_SCORE  # figures and accounting notes do not count
    document.paragraphs.append("We will close 40 stores. About 900 employees are affected.")
    assert needed(document) == MIN_SCORE_IN_BAD_NEWS


def test_a_news_quote_missing_from_the_article_uses_the_quotes_alone(repo, document):
    document.kind = "news"
    document.context = ["An unrelated article text that never contains the quoted words."]
    built = builder(repo).build(document)
    assert not any("article's words" in note for note in built.notes)
    assert built.puzzle["quote"] in built.puzzle["revealSteps"][0]


def test_a_brand_to_review_warns_in_its_suggestions(repo, document):
    from dataclasses import replace

    document.brand = replace(document.brand, review="check the founding year")
    built = Builder(Content(repo), FakeClassifier(), use_wikidata=False).build(document)
    assert "company facts to check (brands.toml): check the founding year" in built.notes
