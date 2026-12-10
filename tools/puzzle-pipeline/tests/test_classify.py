from puzzle_pipeline.classify import MEANINGS, NOT_BAD_NEWS, NotBadNews, choose_meaning, tragedy

import pytest

from conftest import FakeClassifier


class Ranked:
    """Scores the meanings in a fixed order: Layoffs first, then the order of MEANINGS."""

    def __call__(self, text, labels, multi_label):
        return {label: (0.0 if label == NOT_BAD_NEWS else 1.0 / (i + 1)) for i, label in enumerate(labels)}


def test_answer_and_nearest_wrong_options():
    meaning = choose_meaning(Ranked(), "text", seed="https://example.com/a")
    labels = list(MEANINGS)
    assert meaning.label == labels[0]
    assert meaning.options[meaning.correct] == labels[0]
    assert sorted(meaning.options) == sorted(labels[:4])


def test_answer_position_varies_with_the_seed():
    positions = {choose_meaning(Ranked(), "text", seed=f"https://example.com/{i}").correct for i in range(40)}
    assert positions == {0, 1, 2, 3}


def test_good_news_raises():
    with pytest.raises(NotBadNews):
        choose_meaning(FakeClassifier(bad_news=False), "text", seed="s")


def test_tragedy_words_anywhere_in_the_full_text():
    assert tragedy(FakeClassifier(), "We will realign our teams.", "Two workers were injured.") == 'mentions "injured"'
    assert tragedy(FakeClassifier(), "We will realign our teams.") is None


def test_figurative_uses_and_filing_wording_are_not_tragedies():
    calm = "We will realign our teams."
    assert tragedy(FakeClassifier(), calm, "It follows a long bidding war for the studio.") is None
    assert tragedy(FakeClassifier(), calm, "We get one shot at this. The app crashed for some users.") is None
    risk = "Results could cause concern because of war or hostility, pandemics and other events."
    assert tragedy(FakeClassifier(), calm, risk) is None
    assert tragedy(FakeClassifier(), calm, "The war forced us to close the plant.") == 'mentions "war"'


def test_a_stated_meaning_is_the_answer_even_when_ranked_lower():
    meaning = choose_meaning(Ranked(), "text", seed="s", stated=["Data breach"])
    assert meaning.label == "Data breach"
    assert len(set(meaning.options)) == 4 and meaning.options[meaning.correct] == "Data breach"
