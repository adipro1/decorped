from puzzle_pipeline.euphemism import pick_quote, score, trim_quote_marks


def test_scores_euphemisms_and_ignores_plain_sentences():
    assert score("As part of our efforts to streamline the organization, we will realign our teams.").score >= 4
    assert score("We had a nice quarter and launched two new apps for our customers.").score == 0


def test_blunt_and_boilerplate_sentences_score_zero():
    assert score("We are laying off staff and the layoffs will realign and streamline our teams.").score == 0
    assert score("This release contains forward-looking statements about how we streamline and realign.").score == 0


def test_too_short_or_too_long_scores_zero():
    assert score("We will realign.").score == 0
    assert score("We will realign " + "and streamline " * 30 + "teams.").score == 0


def test_pick_quote_joins_a_scoring_neighbour():
    sentences = [
        "Today we shared news.",
        "We have made the difficult decision to realign our teams around our core priorities.",
        "We are deeply grateful to the impacted team members for everything they have built.",
        "More details will follow.",
    ]
    pick = pick_quote(sentences, forbidden=lambda s: False)
    assert (pick.start, pick.end) == (1, 2)


def test_pick_quote_skips_forbidden_sentences():
    sentences = ["We have made the difficult decision to realign our teams around our core priorities."]
    assert pick_quote(sentences, forbidden=lambda s: True) is None


def test_trim_quote_marks_only_removes_unmatched_marks():
    assert trim_quote_marks("“This is a difficult decision for all of us.") == "This is a difficult decision for all of us."
    assert trim_quote_marks("It is a “new chapter” for us.") == "It is a “new chapter” for us."
    assert trim_quote_marks('We will realign our teams."') == "We will realign our teams."
