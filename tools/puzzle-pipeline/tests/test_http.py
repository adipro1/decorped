from puzzle_pipeline import http


def test_contact_email_goes_only_to_the_sec(monkeypatch):
    monkeypatch.setenv("PIPELINE_USER_AGENT", "Example pipeline contact@example.com")
    assert http.user_agent_for("efts.sec.gov") == "Example pipeline contact@example.com"
    assert http.user_agent_for("www.sec.gov") == "Example pipeline contact@example.com"
    for host in ("query.wikidata.org", "en.wikipedia.org", "api.gdeltproject.org", "news.example.com", "notsec.gov"):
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


def test_get_without_retry_uses_the_plain_session_and_can_skip_the_check(monkeypatch):
    used = []

    class Response:
        status_code = 429

        def raise_for_status(self):
            raise AssertionError("checked")

    class Session:
        def __init__(self, name):
            self.name = name

        def get(self, url, **kwargs):
            used.append(self.name)
            return Response()

    monkeypatch.setattr(http, "session", lambda: Session("retrying"))
    monkeypatch.setattr(http, "plain_session", lambda: Session("plain"))
    assert http.get("https://example.org/x", retry=False, check=False).status_code == 429
    assert used == ["plain"]
