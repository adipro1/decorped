"""One shared HTTP session for many threads: a User-Agent per site (the SEC's carries a contact email),
retries, per-site pacing and concurrency limits, and a circuit breaker for sites that stop answering."""
from __future__ import annotations

import os
import threading
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, Iterable, TypeVar
from urllib.parse import urlparse

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Every site gets this name and the repository URL, which Wikidata and Wikipedia ask bots to give.
DEFAULT_USER_AGENT = "Decorped puzzle pipeline (https://github.com/adipro1/decorped)"
# Only the SEC requires a contact email. PIPELINE_USER_AGENT holds it, e.g.
# "Decorped puzzle pipeline you@example.com", and the pipeline sends it to SEC hosts and nowhere else.
SEC_HOST_SUFFIX = "sec.gov"

# Seconds to connect and to wait for the server's answer. A site slower than this is treated as down.
TIMEOUT = (10, 20)
# Minimum seconds between two requests to one site. The SEC allows 10 requests per second across all
# of its hosts, so every *.sec.gov host shares one schedule.
SITE_DELAY = {SEC_HOST_SUFFIX: 0.12, "bing.com": 0.4, "wikidata.org": 0.2, "wikipedia.org": 0.2}
# Requests open at the same time to one site. Sites not listed get DEFAULT_PER_SITE.
PER_SITE = {"bing.com": 2}
DEFAULT_PER_SITE = 4
# Worker threads for map_concurrently: requests to different sites run at the same time.
WORKERS = 24
# Once a host has failed this many requests (each after its retries), and at least as many as it
# answered, the pipeline stops asking it for the rest of the run, so one site that keeps timing out
# cannot stall the whole run. A host that answers most requests is not cut off by a few failures.
MAX_HOST_FAILURES = 3

# Longest wait a site's Retry-After header can ask for; a site asking for more is retried sooner.
MAX_RETRY_AFTER = 30

T = TypeVar("T")
R = TypeVar("R")


class HostDown(requests.ConnectionError):
    """The host failed too often (see MAX_HOST_FAILURES); the pipeline no longer asks it."""


_lock = threading.Lock()
_next_slot: dict[str, float] = defaultdict(float)
_site_slots: dict[str, threading.BoundedSemaphore] = {}
_host_failures: dict[str, int] = defaultdict(int)
_host_successes: dict[str, int] = defaultdict(int)
_local = threading.local()


def site_of(host: str) -> str:
    """The key that pacing and limits use: the listed site a host belongs to, or else the host itself."""
    for site in (*SITE_DELAY, *PER_SITE):
        if host == site or host.endswith("." + site):
            return site
    return host


def sec_user_agent() -> str:
    """The User-Agent for SEC hosts: PIPELINE_USER_AGENT, or the default when it is not set."""
    return os.environ.get("PIPELINE_USER_AGENT") or DEFAULT_USER_AGENT


def user_agent_for(host: str) -> str:
    """The contact email goes only to the SEC; every other site gets the default User-Agent."""
    is_sec = host == SEC_HOST_SUFFIX or host.endswith("." + SEC_HOST_SUFFIX)
    return sec_user_agent() if is_sec else DEFAULT_USER_AGENT


class _Retry(Retry):
    """Retry that waits at most MAX_RETRY_AFTER seconds, whatever Retry-After asks for."""

    def get_retry_after(self, response):
        wait = super().get_retry_after(response)
        return None if wait is None else min(wait, MAX_RETRY_AFTER)


def session() -> requests.Session:
    """This thread's session with automatic retries (requests.Session is not safe to share)."""
    if getattr(_local, "session", None) is None:
        s = requests.Session()
        # A read timeout is not retried: a server that did not answer in 20 seconds rarely answers on
        # a second try, and every try holds one of the site's PER_SITE slots for the whole wait.
        retry = _Retry(
            total=3, connect=2, read=0, status=3, backoff_factor=1, status_forcelist=(429, 500, 502, 503, 504)
        )
        s.mount("https://", HTTPAdapter(max_retries=retry, pool_connections=64, pool_maxsize=DEFAULT_PER_SITE * 2))
        _local.session = s
    return _local.session


def _wait_for_slot(site: str) -> None:
    """Sleeps until this request's turn: requests to one site start at least SITE_DELAY apart."""
    delay = SITE_DELAY.get(site, 0.0)
    if not delay:
        return
    with _lock:
        now = time.monotonic()
        start = max(now, _next_slot[site])
        _next_slot[site] = start + delay
    if start > now:
        time.sleep(start - now)


def _site_slot(site: str) -> threading.BoundedSemaphore:
    with _lock:
        if site not in _site_slots:
            _site_slots[site] = threading.BoundedSemaphore(PER_SITE.get(site, DEFAULT_PER_SITE))
        return _site_slots[site]


def is_down(host: str) -> bool:
    failures = _host_failures[host]
    return failures >= MAX_HOST_FAILURES and failures >= _host_successes[host]


def get(url: str, **kwargs) -> requests.Response:
    """GET with per-site pacing and limits; raises HTTP errors, and HostDown once the host has failed
    too often."""
    host = urlparse(url).hostname or ""
    if is_down(host):
        raise HostDown(f"{host} failed {_host_failures[host]} requests: skipped for the rest of this run")
    site = site_of(host)
    kwargs.setdefault("timeout", TIMEOUT)
    kwargs["headers"] = {**kwargs.get("headers", {}), "User-Agent": user_agent_for(host)}
    with _site_slot(site):
        _wait_for_slot(site)
        try:
            response = session().get(url, **kwargs)
        except (requests.ConnectionError, requests.Timeout):
            with _lock:
                _host_failures[host] += 1
            raise
    with _lock:
        _host_successes[host] += 1
    response.raise_for_status()
    return response


def map_concurrently(fn: Callable[[T], R], items: Iterable[T], workers: int = WORKERS) -> list[R]:
    """fn(item) for every item, many at a time, results in the order of `items`. `fn` handles its own
    errors: an exception it raises stops the whole map."""
    items = list(items)
    if len(items) <= 1:
        return [fn(item) for item in items]
    with ThreadPoolExecutor(max_workers=min(workers, len(items))) as pool:
        return list(pool.map(fn, items))


def reset() -> None:
    """Forgets pacing and failed hosts (between tests, or between two runs in one process)."""
    with _lock:
        _next_slot.clear()
        _site_slots.clear()
        _host_failures.clear()
        _host_successes.clear()
