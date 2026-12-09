"""One shared HTTP session: a User-Agent per site (the SEC's carries a contact email), retries and pacing."""
from __future__ import annotations

import os
import time
from urllib.parse import urlparse

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Every site gets this name and the repository URL, which Wikidata and Wikipedia ask bots to give.
DEFAULT_USER_AGENT = "Decorped puzzle pipeline (https://github.com/adipro1/decorped)"
# Only the SEC requires a contact email. PIPELINE_USER_AGENT holds it, e.g.
# "Decorped puzzle pipeline you@example.com", and the pipeline sends it to SEC hosts and nowhere else.
SEC_HOST_SUFFIX = "sec.gov"

# Minimum seconds between two requests to the same host. SEC allows 10 per second, GDELT one per 5.
_HOST_DELAY = {"efts.sec.gov": 0.2, "www.sec.gov": 0.2, "api.gdeltproject.org": 5.5}
_last_request: dict[str, float] = {}
_session: requests.Session | None = None
_plain_session: requests.Session | None = None


def sec_user_agent() -> str:
    """The User-Agent for SEC hosts: PIPELINE_USER_AGENT, or the default when it is not set."""
    return os.environ.get("PIPELINE_USER_AGENT") or DEFAULT_USER_AGENT


def user_agent_for(host: str) -> str:
    """The contact email goes only to the SEC; every other site gets the default User-Agent."""
    is_sec = host == SEC_HOST_SUFFIX or host.endswith("." + SEC_HOST_SUFFIX)
    return sec_user_agent() if is_sec else DEFAULT_USER_AGENT


def session() -> requests.Session:
    global _session
    if _session is None:
        s = requests.Session()
        retry = Retry(total=4, backoff_factor=2, status_forcelist=(429, 500, 502, 503, 504))
        s.mount("https://", HTTPAdapter(max_retries=retry))
        _session = s
    return _session


def plain_session() -> requests.Session:
    """A session without automatic retries, for callers that pace their own (GDELT)."""
    global _plain_session
    if _plain_session is None:
        _plain_session = requests.Session()
    return _plain_session


def get(url: str, *, retry: bool = True, check: bool = True, **kwargs) -> requests.Response:
    """GET with per-host pacing. retry=False skips the quick automatic retries; check=False returns HTTP errors."""
    host = urlparse(url).hostname or ""
    wait = _HOST_DELAY.get(host, 0.0) - (time.monotonic() - _last_request.get(host, 0.0))
    if wait > 0:
        time.sleep(wait)
    kwargs.setdefault("timeout", 30)
    kwargs["headers"] = {**kwargs.get("headers", {}), "User-Agent": user_agent_for(host)}
    try:
        response = (session() if retry else plain_session()).get(url, **kwargs)
    finally:
        _last_request[host] = time.monotonic()
    if check:
        response.raise_for_status()
    return response
