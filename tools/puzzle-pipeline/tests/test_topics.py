import re

from puzzle_pipeline.classify import MEANINGS
from puzzle_pipeline.topics import PLAIN, blunt, plain_sentences, stated, states_bad_news


def test_every_topic_is_a_meaning():
    assert set(PLAIN) <= set(MEANINGS)


def test_headlines_state_their_bad_news():
    assert stated("Example Corp A cuts 400 jobs in restructuring") == ["Layoffs"]
    assert "Service shutting down" in stated("Example Corp A to shut down its Gizmo app")
    assert "Event cancelled" in stated("Example Corp A cancels its summer showcase")
    assert "Service outage" in stated("Example Corp A services mostly fixed after 24-hour outage")
    assert stated("Example Corp A launches two new apps") == []


def test_euphemisms_are_not_blunt():
    assert blunt("About 1,200 employees are affected by the changes.")
    assert not blunt("We are concentrating talent in fewer cities to move faster.")


def test_plain_sentences_finds_the_facts():
    text = "The company had a busy year. It said it will lay off 200 workers. Shares rose."
    assert plain_sentences([text]) == ["It said it will lay off 200 workers."]


def test_bad_news_needs_a_headline_or_two_sentences_with_the_same_meaning():
    assert states_bad_news("Example Corp A closes 30 stores", [])
    assert not states_bad_news("A new app", ["Our supply chain had a delay last spring. We love apps."])
    assert states_bad_news("A new app", ["There was a delay last spring.", "We are cutting 50 jobs."])
    far_apart = ["There was a delay last spring.", "We love apps. " * 10, "We are cutting 50 jobs."]
    assert not states_bad_news("A new app", far_apart)
    assert states_bad_news("An update", ["We are cutting 50 jobs.", "Severance pay continues to March."])


def test_ignored_labels_and_skipped_sentences_do_not_count():
    texts = ["Revenue declined 4% this year. Profits fell in every region."]
    assert states_bad_news("Results", texts)
    assert not states_bad_news("Results", texts, ignore=["Profits falling"])
    assert stated("Sales fell and 200 jobs go.", ignore=["Profits falling"]) == ["Layoffs"]
    footnote = re.compile("footnote")
    assert plain_sentences(["A footnote on 200 jobs. We cut 50 jobs."], skip=footnote) == ["We cut 50 jobs."]
