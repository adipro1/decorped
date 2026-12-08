"""One shared HTTP session: a contact User-Agent (SEC requires one), retries and polite pacing."""
from __future__ import annotations

import os
import time
from urllib.parse import urlparse

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# SEC and Wikidata ask automated clients to name themselves and give a contact address.
# Set PIPELINE_USER_AGENT, e.g. "Decorped puzzle pipeline you@example.com".
DEFAULT_USER_AGENT = "Decorped puzzle pipeline (https://github.com/adipro1/decorped)"

# Minimum seconds between two requests to the same host. SEC allows 10 per second, GDELT one per 5.
_HOST_DELAY = {"efts.sec.gov": 0.2, "www.sec.gov": 0.2, "api.gdeltproject.org": 5.5}
_last_request: dict[str, float] = {}
_session: requests.Session | None = None


def user_agent() -> str:
    return os.environ.get("PIPELINE_USER_AGENT") or DEFAULT_USER_AGENT


def session() -> requests.Session:
    global _session
    if _session is None:
        s = requests.Session()
        retry = Retry(total=4, backoff_factor=2, status_forcelist=(429, 500, 502, 503, 504))
        s.mount("https://", HTTPAdapter(max_retries=retry))
        s.headers["User-Agent"] = user_agent()
        _session = s
    return _session


def get(url: str, **kwargs) -> requests.Response:
    """GET with per-host pacing; raises for HTTP errors."""
    host = urlparse(url).hostname or ""
    wait = _HOST_DELAY.get(host, 0.0) - (time.monotonic() - _last_request.get(host, 0.0))
    if wait > 0:
        time.sleep(wait)
    kwargs.setdefault("timeout", 30)
    try:
        response = session().get(url, **kwargs)
    finally:
        _last_request[host] = time.monotonic()
    response.raise_for_status()
    return response
