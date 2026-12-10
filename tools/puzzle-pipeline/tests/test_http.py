from puzzle_pipeline import http


def test_contact_email_goes_only_to_the_sec(monkeypatch):
    monkeypatch.setenv("PIPELINE_USER_AGENT", "Example pipeline contact@example.com")
    assert http.user_agent_for("efts.sec.gov") == "Example pipeline contact@example.com"
    assert http.user_agent_for("www.sec.gov") == "Example pipeline contact@example.com"
    for host in ("query.wikidata.org", "en.wikipedia.org", "www.bing.com", "news.example.com", "notsec.gov"):
        assert http.user_agent_for(host) == http.DEFAULT_USER_AGENT
        assert "@" not in http.user_agent_for(host)


def test_sec_falls_back_to_the_default(monkeypatch):
    monkeypatch.delenv("PIPELINE_USER_AGENT", raising=False)
    assert http.user_agent_for("www.sec.gov") == http.DEFAULT_USER_AGENT


def test_get_sends_the_header_for_the_host(monkeypatch):
    sent = {}

    class Response:
        def raise_for_status(self):
            pass

    class Session:
        def get(self, url, **kwargs):
            sent[url] = kwargs["headers"]["User-Agent"]
            return Response()

    monkeypatch.setenv("PIPELINE_USER_AGENT", "Example pipeline contact@example.com")
    monkeypatch.setattr(http, "session", lambda: Session())
    http.get("https://www.sec.gov/files/x.json")
    http.get("https://query.wikidata.org/sparql")
    assert sent == {
        "https://www.sec.gov/files/x.json": "Example pipeline contact@example.com",
        "https://query.wikidata.org/sparql": http.DEFAULT_USER_AGENT,
    }


def test_map_concurrently_keeps_the_order_of_the_items():
    import time

    def slow_echo(n):
        time.sleep(0.01 * (5 - n))
        return n * 10

    assert http.map_concurrently(slow_echo, range(5)) == [0, 10, 20, 30, 40]


def test_a_host_that_keeps_failing_is_skipped(monkeypatch):
    http.reset()
    calls = []

    class Session:
        def get(self, url, **kwargs):
            calls.append(url)
            if "down.example.org" in url:
                raise http.requests.ConnectionError("timed out")
            return type("Response", (), {"raise_for_status": lambda self: None})()

    monkeypatch.setattr(http, "session", lambda: Session())
    for _ in range(http.MAX_HOST_FAILURES):
        try:
            http.get("https://down.example.org/page")
        except http.requests.ConnectionError:
            pass
    try:
        http.get("https://down.example.org/page")
        raise AssertionError("expected HostDown")
    except http.HostDown:
        pass
    assert len(calls) == http.MAX_HOST_FAILURES  # the last request never went out
    http.get("https://up.example.org/page")  # other hosts are not affected
    http.reset()


def test_sec_hosts_share_one_pace():
    assert http.site_of("efts.sec.gov") == http.site_of("data.sec.gov") == http.site_of("www.sec.gov") == "sec.gov"
    assert http.site_of("www.bing.com") == "bing.com"
    assert http.site_of("news.example.org") == "news.example.org"


def test_a_host_that_mostly_answers_stays_in_use(monkeypatch):
    http.reset()
    replies = iter([True] * 5 + [False] * 3 + [True])

    class Session:
        def get(self, url, **kwargs):
            if not next(replies):
                raise http.requests.ConnectionError("timed out")
            return type("Response", (), {"raise_for_status": lambda self: None})()

    monkeypatch.setattr(http, "session", lambda: Session())
    for _ in range(8):
        try:
            http.get("https://flaky.example.org/page")
        except http.requests.ConnectionError:
            pass
    http.get("https://flaky.example.org/page")  # 3 failures but 5 answers: not cut off
    http.reset()
