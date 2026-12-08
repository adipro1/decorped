from dataclasses import replace
from datetime import date

import requests

from puzzle_pipeline.documents import mentions, plain
from puzzle_pipeline.sources import news
from puzzle_pipeline.sources.news import allowed, quoted_segments

from conftest import BRAND


def test_plain_and_mentions_match_content_rules():
    assert plain("Exämple  Corp-A!") == " example corp a "
    assert mentions("Thanks, EXAMPLE corp a.", "Example Corp A")
    assert not mentions("Examples Corp Alpha", "Example Corp A")


def test_quoted_segments_need_attribution():
    paragraphs = [
        "“We have made the difficult decision to realign our teams,” a spokesperson said.",
        "“This is a bad sign for the whole industry and its workers,” an analyst wrote in a note.",
        "“Nothing will change for the people who use our app every day,” said a user.",
        "“We are evolving our pricing to keep investing in the service,” Example Corp A said on Monday.",
    ]
    assert quoted_segments(paragraphs, BRAND) == [
        "We have made the difficult decision to realign our teams",
        "We are evolving our pricing to keep investing in the service",
    ]


def test_allowed_domains():
    assert allowed("https://www.example.org/story", ("example.org",))
    assert allowed("https://news.example.org/story", ("example.org",))
    assert not allowed("http://example.org/story", ("example.org",))
    assert not allowed("https://badexample.org/story", ("example.org",))


def test_rss_entry_date_reads_utc():
    import time

    from puzzle_pipeline.sources.rss import entry_date

    parsed = time.strptime("2026-01-15 23:30", "%Y-%m-%d %H:%M")
    assert entry_date({"published_parsed": parsed}).isoformat() == "2026-01-15"


def test_news_stops_after_repeated_gdelt_failures(monkeypatch):
    searched = []

    def unreachable(url, **kwargs):
        searched.append(kwargs["params"]["query"])
        raise requests.ConnectionError("Remote end closed connection without response")

    monkeypatch.setattr(news.http, "get", unreachable)
    brands = [replace(BRAND, name=f"Example Corp {n}") for n in range(6)]
    assert news.fetch(brands, ("example.org",), date(2026, 12, 1), date(2026, 12, 8)) == []
    assert len(searched) == news.MAX_FAILURES_IN_A_ROW
