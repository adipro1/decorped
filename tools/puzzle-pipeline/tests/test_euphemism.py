from puzzle_pipeline.euphemism import MIN_SCORE_IN_BAD_NEWS, could_score, pick_quote, score, trim_quote_marks


def test_scores_euphemisms_and_ignores_plain_sentences():
    assert score("As part of our efforts to streamline the organization, we will realign our teams.").score >= 4
    assert score("We had a nice quarter and launched two new apps for our customers.").score == 0


def test_blunt_and_boilerplate_sentences_score_zero():
    assert score("We are laying off staff and the layoffs will realign and streamline our teams.").score == 0
    assert score("This release contains forward-looking statements about how we streamline and realign.").score == 0
    footnote = "These consist of expenses related to our realignment, stock-based compensation and other charges."
    assert score(footnote).score == 0
    bullet = "• our ability to realign and streamline our teams amid evolving trends in our industry;"
    assert score(bullet).score == 0
    measure = "We believe it is useful for investors to see how we streamline and realign our teams."
    assert score(measure).score == 0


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


def test_pick_quote_joins_the_sentence_before():
    sentences = [
        "Today we are saying goodbye to many colleagues across our teams.",
        "This is the hardest kind of decision we make as a company.",
        "More details will follow.",
    ]
    pick = pick_quote(sentences, forbidden=lambda s: False)
    assert (pick.start, pick.end) == (0, 1)


def test_could_score_rules_out_documents_without_enough_euphemism():
    assert could_score("We will streamline the team. Later we realign the plan.")
    assert not could_score("We launched two new apps for our customers today. They are great.")


def test_documents_about_bad_news_accept_milder_euphemisms():
    mild = "We are reimagining every process and every team across our whole company."
    assert pick_quote([mild], forbidden=lambda s: False) is None
    assert pick_quote([mild], forbidden=lambda s: False, needed=MIN_SCORE_IN_BAD_NEWS) is not None


def test_plain_bad_news_is_never_a_quote():
    assert score("We are reimagining every team, which means cutting 300 jobs this year.").score == 0
    assert score("We will streamline the team and realign it as the service shuts down.").score == 0


def test_fragments_score_only_when_allowed():
    fragment = "simplify how we work and realign our teams around the products that matter most"
    assert score(fragment).score == 0
    assert score(fragment, fragments=True).score > 0


def test_a_quote_never_joins_a_sentence_without_end_punctuation():
    first = "We will streamline the organization and realign our teams"  # a quoted fragment, no full stop
    second = "As a result, we made the difficult decision to say goodbye to some colleagues."
    pick = pick_quote([first, second], forbidden=lambda s: False)
    assert (pick.start, pick.end) == (1, 1)
