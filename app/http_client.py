import logging
import random
import threading
import time
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import httpx

log = logging.getLogger(__name__)
RETRY_STATUS = {429, 500, 502, 503, 504}


class BlockedError(Exception):
    """robots.txt запрещает или сайт ответил 401/403. Обходов нет — адаптер пропускается."""


class HttpClient:
    def __init__(self, cfg: dict, user_agent: str):
        self.timeout = cfg.get("timeout", 20)
        self.retries = cfg.get("retries", 3)
        self.backoff = cfg.get("backoff_base", 2.0)
        self.min_interval = cfg.get("min_interval_per_host", 3.0)
        self.respect_robots = cfg.get("respect_robots", True)
        self.ua = user_agent
        self.client = httpx.Client(headers={"User-Agent": user_agent}, timeout=self.timeout,
                                   follow_redirects=True)
        self._last: dict[str, float] = {}
        self._robots: dict[str, RobotFileParser | None] = {}
        self._lock = threading.Lock()

    def _throttle(self, host: str) -> None:
        with self._lock:
            wait = self._last.get(host, 0) + self.min_interval - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            self._last[host] = time.monotonic()

    def allowed(self, url: str) -> bool:
        if not self.respect_robots:
            return True
        p = urlsplit(url)
        base = f"{p.scheme}://{p.netloc}"
        if base not in self._robots:
            rp = RobotFileParser()
            try:
                r = self.client.get(f"{base}/robots.txt")
                if r.status_code == 200:
                    rp.parse(r.text.splitlines())
                    self._robots[base] = rp
                else:
                    self._robots[base] = None  # robots нет -> разрешено
            except httpx.HTTPError:
                log.warning("robots.txt unavailable for %s, assuming allowed", base)
                self._robots[base] = None
        rp = self._robots[base]
        return True if rp is None else rp.can_fetch(self.ua, url)

    def get(self, url: str, **kw) -> httpx.Response:
        if not self.allowed(url):
            raise BlockedError(f"robots.txt disallows {url}")
        host = urlsplit(url).netloc
        last_exc: Exception | None = None
        for attempt in range(self.retries + 1):
            self._throttle(host)
            try:
                r = self.client.get(url, **kw)
                if r.status_code in (401, 403):
                    raise BlockedError(f"{r.status_code} from {host}")
                if r.status_code in RETRY_STATUS:
                    ra = r.headers.get("Retry-After", "")
                    delay = int(ra) if ra.isdigit() else self.backoff ** (attempt + 1)
                    log.warning("%s -> %s, retry in %.1fs", url, r.status_code, delay)
                    time.sleep(delay + random.random())
                    last_exc = httpx.HTTPStatusError("retryable", request=r.request, response=r)
                    continue
                r.raise_for_status()
                return r
            except httpx.TransportError as e:
                last_exc = e
                delay = self.backoff ** (attempt + 1) + random.random()
                log.warning("%s transport error %s, retry in %.1fs", url, e, delay)
                time.sleep(delay)
        raise last_exc or RuntimeError("request failed")
