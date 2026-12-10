from datetime import date

from puzzle_pipeline.documents import mentions, plain
from puzzle_pipeline.sources import edgar, news, rss
from puzzle_pipeline.sources.news import allowed, article_url, quoted_segments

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


def test_a_quoted_paragraph_takes_the_attribution_before_it():
    paragraphs = [
        "Example Corp A announced the changes in a blog post on Monday.",
        "“We are simplifying how we work so that our teams can focus on what matters most.",
        "“That is why we are acting now and changing how we organize our leadership,” it ends.",
        "An analyst said: “This was expected by everyone who follows the company closely.”",
        "“This quote follows an analyst and is not the company's words at all.",
    ]
    assert quoted_segments(paragraphs, BRAND) == [
        "We are simplifying how we work so that our teams can focus on what matters most.",
        "That is why we are acting now and changing how we organize our leadership",
    ]


def test_article_url_unwraps_bing_links():
    link = "http://www.bing.com/news/apiclick.aspx?ref=FexRss&url=https%3a%2f%2fexample.org%2fstory%3fid%3d1&c=5"
    assert article_url(link) == "https://example.org/story?id=1"
    assert article_url("https://example.org/plain") == "https://example.org/plain"


class FakeResponse:
    def __init__(self, text: str):
        self.text = text
        self.content = text.encode()

    def json(self):
        import json

        return json.loads(self.text)


def rss_feed(*items: tuple[str, str, str]) -> str:
    entries = "".join(
        f"<item><title>{title}</title><link>{link}</link><pubDate>{day}</pubDate></item>"
        for title, link, day in items
    )
    return f'<?xml version="1.0"?><rss version="2.0"><channel><title>t</title>{entries}</channel></rss>'


ARTICLE = (
    "<html><body><article>"
    "<p>Example Corp A said in a statement on Monday that it would change how its teams work.</p>"
    "<p>“We have made the difficult decision to realign our teams around our core priorities,” "
    "a spokesperson said.</p>"
    "<p>The company did not say how many people were affected by the change in its plans.</p>"
    "</article></body></html>"
)


def test_news_fetch_reads_quotes_from_allowed_recent_articles(monkeypatch):
    bing = "http://www.bing.com/news/apiclick.aspx?url="
    feed = rss_feed(
        ("Story", bing + "https%3a%2f%2fexample.org%2fa", "Mon, 07 Dec 2026 10:00:00 GMT"),
        ("Old story", bing + "https%3a%2f%2fexample.org%2fold", "Mon, 02 Nov 2026 10:00:00 GMT"),
        ("Elsewhere", bing + "https%3a%2f%2felsewhere.example%2fb", "Mon, 07 Dec 2026 10:00:00 GMT"),
    )
    fetched = []

    def get(url, **kwargs):
        fetched.append(url)
        return FakeResponse(feed if "bing.com" in url else ARTICLE)

    monkeypatch.setattr(news.http, "get", get)
    docs = news.fetch([BRAND], ("example.org",), ("layoffs", "price increase"), date(2026, 12, 1), date(2026, 12, 8))
    assert [d.url for d in docs] == ["https://example.org/a"]
    assert docs[0].paragraphs == ["We have made the difficult decision to realign our teams around our core priorities"]
    assert (docs[0].kind, docs[0].date) == ("news", "2026-12-07")
    # Two searches, and the article both found is read once.
    assert sorted(fetched) == ["https://example.org/a", news.BING_URL, news.BING_URL]


def test_a_failed_news_search_skips_only_that_search(monkeypatch):
    def get(url, **kwargs):
        if "price" in kwargs["params"]["q"]:
            raise news.http.HostDown("down")
        return FakeResponse(rss_feed())

    monkeypatch.setattr(news.http, "get", get)
    assert news.fetch([BRAND], ("example.org",), ("layoffs", "price"), date(2026, 12, 1), date(2026, 12, 8)) == []


def test_edgar_lists_8k_and_6k_filings_in_the_date_range():
    submissions = {
        "filings": {
            "recent": {
                "form": ["8-K", "4", "6-K", "8-K"],
                "filingDate": ["2026-12-05", "2026-12-04", "2026-12-03", "2026-10-01"],
                "accessionNumber": ["0000000001-26-000002", "x", "0000000001-26-000001", "y"],
                "items": ["2.05,9.01", "", "", "7.01"],
            }
        }
    }
    filings = edgar.filings_in(submissions, BRAND, "0000000001", date(2026, 12, 1), date(2026, 12, 8))
    assert [(f.form, f.filed, f.items) for f in filings] == [
        ("8-K", "2026-12-05", frozenset({"2.05", "9.01"})),
        ("6-K", "2026-12-03", frozenset()),
    ]
    assert filings[0].index_url == (
        "https://www.sec.gov/Archives/edgar/data/1/000000000126000002/0000000001-26-000002-index.html"
    )


def index_page(*rows: tuple[str, str]) -> str:
    cells = "".join(
        f'<tr><td>{i}</td><td>d</td><td><a href="{href}">f</a></td><td>{kind}</td><td>1</td></tr>'
        for i, (href, kind) in enumerate(rows)
    )
    return f'<table class="tableFile"><tr><th>Seq</th></tr>{cells}</table>'


def test_edgar_reads_exhibits_and_only_announcement_bodies():
    def filing(form, items=()):
        return edgar.Filing(BRAND, "1", "0000000001-26-000001", form, "2026-12-03", frozenset(items))

    base = "/Archives/edgar/data/1/000000000126000001/"
    page = index_page(
        ("/ix?doc=" + base + "body.htm", "8-K"), (base + "ex99.htm", "EX-99.1"), (base + "x.xsd", "EX-101.SCH")
    )
    url = "https://www.sec.gov" + base
    assert edgar.documents_in_index(page, filing("8-K", ["7.01"])) == [(url + "ex99.htm", True)]
    assert edgar.documents_in_index(page, filing("8-K", ["2.05"])) == [(url + "ex99.htm", True), (url + "body.htm", False)]
    # A 6-K's own text is read when it has no exhibit, since it is then the announcement itself.
    six_k = index_page((base + "body.htm", "6-K"))
    assert edgar.documents_in_index(six_k, filing("6-K")) == [(url + "body.htm", False)]
    with_exhibit = index_page((base + "body.htm", "6-K"), (base + "ex99.htm", "EX-99.1"))
    assert edgar.documents_in_index(with_exhibit, filing("6-K")) == [(url + "ex99.htm", True)]


def test_rss_reads_posts_in_the_date_range(monkeypatch):
    from dataclasses import replace

    feed = rss_feed(
        ("New", "https://example.org/new", "Mon, 07 Dec 2026 10:00:00 GMT"),
        ("Old", "https://example.org/old", "Mon, 02 Nov 2026 10:00:00 GMT"),
    )
    monkeypatch.setattr(rss.http, "get", lambda url, **kw: FakeResponse(feed if url.endswith(".rss") else ARTICLE))
    brand = replace(BRAND, feeds=("https://example.org/feed.rss",))
    docs = rss.fetch([brand], date(2026, 12, 1), date(2026, 12, 8))
    assert [(d.url, d.title, d.kind) for d in docs] == [("https://example.org/new", "New", "official")]


def test_edgar_fetch_reads_the_filings_of_watched_companies(monkeypatch):
    import json

    base = "/Archives/edgar/data/1/000000000126000001/"
    pages = {
        edgar.TICKERS_URL: json.dumps({"0": {"ticker": "EXA", "cik_str": 1}}),
        edgar.SUBMISSIONS_URL.format(cik="0000000001"): json.dumps(
            {
                "filings": {
                    "recent": {
                        "form": ["8-K"],
                        "filingDate": ["2026-12-05"],
                        "accessionNumber": ["0000000001-26-000001"],
                        "items": ["7.01"],
                    }
                }
            }
        ),
        "https://www.sec.gov" + base + "0000000001-26-000001-index.html": index_page(
            (base + "body.htm", "8-K"), (base + "ex99.htm", "EX-99.1")
        ),
        "https://www.sec.gov" + base + "ex99.htm": ARTICLE,
    }
    monkeypatch.setenv("PIPELINE_USER_AGENT", "Example pipeline contact@example.com")
    monkeypatch.setattr(edgar.http, "get", lambda url, **kw: FakeResponse(pages[url]))
    docs = edgar.fetch([BRAND], date(2026, 12, 1), date(2026, 12, 8))
    assert [(d.url, d.date, d.kind) for d in docs] == [("https://www.sec.gov" + base + "ex99.htm", "2026-12-05", "official")]
    assert docs[0].title == "Example Corp A press release, SEC Form 8-K exhibit (2026-12-05)"


def test_edgar_needs_a_contact_email(monkeypatch):
    monkeypatch.delenv("PIPELINE_USER_AGENT", raising=False)
    monkeypatch.setattr(edgar.http, "get", lambda url, **kw: (_ for _ in ()).throw(AssertionError("requested")))
    assert edgar.fetch([BRAND], date(2026, 12, 1), date(2026, 12, 8)) == []
