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


class FakeResponse:
    def __init__(self, status=200, text="", headers=None):
        self.status_code = status
        self.text = text
        self.headers = headers or {}

    def json(self):
        import json

        return json.loads(self.text)

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(str(self.status_code))


def test_gdelt_waits_out_its_rate_limit(monkeypatch):
    replies = [
        FakeResponse(429, "Please limit requests to one every 5 seconds"),
        FakeResponse(429, "", {"Retry-After": "7"}),
        FakeResponse(200, '{"articles": [{"url": "https://example.org/a"}]}'),
    ]
    calls, slept = [], []

    def get(url, **kwargs):
        calls.append(kwargs)
        return replies.pop(0)

    monkeypatch.setattr(news.http, "get", get)
    monkeypatch.setattr(news.time, "sleep", slept.append)
    assert news.search({"query": "x"}) == [{"url": "https://example.org/a"}]
    assert slept == [news.RATE_LIMIT_WAITS[0], 7.0]
    # No quick automatic retries on top of these waits.
    assert all(call["retry"] is False for call in calls)


def test_gdelt_rate_limit_text_with_status_200_also_waits(monkeypatch):
    replies = [FakeResponse(200, "Please limit requests to one every 5 seconds."), FakeResponse(200, "{}")]
    slept = []
    monkeypatch.setattr(news.http, "get", lambda url, **kwargs: replies.pop(0))
    monkeypatch.setattr(news.time, "sleep", slept.append)
    assert news.search({"query": "x"}) == []
    assert slept == [news.RATE_LIMIT_WAITS[0]]


def test_gdelt_gives_up_after_every_wait(monkeypatch):
    slept = []
    monkeypatch.setattr(news.http, "get", lambda url, **kwargs: FakeResponse(429, "Please limit requests"))
    monkeypatch.setattr(news.time, "sleep", slept.append)
    try:
        news.search({"query": "x"})
        raise AssertionError("expected RateLimited")
    except news.RateLimited:
        pass
    assert slept == list(news.RATE_LIMIT_WAITS)


def test_plain_text_reply_skips_only_that_brand(monkeypatch):
    searched = []

    def get(url, **kwargs):
        searched.append(kwargs["params"]["query"])
        return FakeResponse(200, "The specified phrase is too short.")

    monkeypatch.setattr(news.http, "get", get)
    brands = [replace(BRAND, name=f"Example Corp {n}") for n in range(6)]
    assert news.fetch(brands, ("example.org",), date(2026, 12, 1), date(2026, 12, 8)) == []
    # Not counted as GDELT failing, so every brand is still searched.
    assert len(searched) == 6
