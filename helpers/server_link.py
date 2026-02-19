import re
import httpx
from logger import Logger

logger = Logger().get_logger()

GITHUB_LINK_URL = "https://raw.githubusercontent.com/duongthang832712810-cyber/link/main/link"

_BASE_CACHE: str | None = None

def _make_httpx_client(*, timeout_s: float = 10.0, proxy_url=None) -> httpx.AsyncClient:
    kwargs = {"timeout": timeout_s}
    if proxy_url:
        try:
            return httpx.AsyncClient(proxies=proxy_url, **kwargs)
        except TypeError:
            return httpx.AsyncClient(proxy=proxy_url, **kwargs)
    return httpx.AsyncClient(**kwargs)

def normalize_base_url(raw: str) -> str | None:
    if not raw:
        return None
    s = raw.strip().strip('"').strip("'")
    if not s:
        return None

    s = s.splitlines()[0].strip()

    s = s.split(",", 1)[0].strip()

    if not re.match(r"^https?://", s, re.IGNORECASE):
        s = "http://" + s

    s = s.rstrip("/")

    m = re.match(r"^(https?://[^\s/]+)(?:/.*)?$", s, re.IGNORECASE)
    if not m:
        return None
    return m.group(1)

def join(base_url: str, path: str) -> str:
    base = base_url.rstrip('/')
    p = path if path.startswith('/') else '/' + path
    return base + p

async def get_base_url(*, proxy_url=None, timeout_s: float = 10.0, fallback: str = "http://127.0.0.1:80") -> str:
    global _BASE_CACHE
    if _BASE_CACHE:
        return _BASE_CACHE

    try:
        async with _make_httpx_client(timeout_s=timeout_s, proxy_url=proxy_url) as client:
            resp = await client.get(GITHUB_LINK_URL)
            if resp.status_code == 200:
                base = normalize_base_url(resp.text or "")
                if base:
                    _BASE_CACHE = base
                    return _BASE_CACHE
    except Exception as e:
        logger.error(f"Failed to fetch server URL: {e}")

    _BASE_CACHE = fallback
    return _BASE_CACHE

def get_base_url_sync(*, proxy_url: str | None = None, timeout_s: float = 10.0, fallback: str = "http://127.0.0.1:80") -> str:

    global _BASE_CACHE
    if _BASE_CACHE:
        return _BASE_CACHE

    try:
        import requests

        proxies = None
        if proxy_url:
            proxies = {"http": proxy_url, "https": proxy_url}

        r = requests.get(GITHUB_LINK_URL, timeout=timeout_s, proxies=proxies)
        if r.status_code == 200:
            base = normalize_base_url(r.text or "")
            if base:
                _BASE_CACHE = base
                return _BASE_CACHE
    except Exception as e:
        logger.error(f"Failed to fetch server URL: {e}")

    _BASE_CACHE = fallback
    return _BASE_CACHE