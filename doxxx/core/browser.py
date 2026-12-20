"""Optional browser transport for JavaScript-rendered sites.

Some platforms only render account data in the browser (client-side SPAs, JS
challenges, age gates). ``browser_validate`` loads the page in headless Chrome
through Playwright and hands the rendered HTML to the same
``process(response)`` callback pattern used by ``generic_validate`` and
``impersonate_validate``.

Playwright is an optional dependency. When it is not installed the validator
returns ``Result.skipped(...)``: nothing was checked and nothing went wrong.
Any other failure, such as a missing Chrome, returns ``Result.error(...)``.
"""

from typing import Any, Callable, Optional
from urllib.parse import unquote, urlparse

from doxxx.core.helpers import get_global_timeout
from doxxx.core.proxy import get_proxy, sanitize_proxy_text
from doxxx.core.result import Result

DEFAULT_TIMEOUT = 30.0

_CHROME_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


class BrowserResponse:
    """Minimal response shape handed to a ``browser_validate`` callback."""

    def __init__(self, status_code: int, text: str, url: str):
        self.status_code = status_code
        self.text = text
        self.url = url


def browser_validate(
    url: str,
    func: Callable[[BrowserResponse], Result],
    show_url: Optional[str] = None,
    wait_for: Optional[str] = None,
    wait_ms: int = 0,
    script: Optional[str] = None,
    cookies: Optional[dict[str, str]] = None,
    channel: str = "chrome",
    headless: bool = True,
) -> Result:
    """Render ``url`` in headless Chrome and pass the page to ``func``.

    ``wait_for`` is an optional CSS selector to wait for before capturing the
    HTML, ``wait_ms`` an extra settle delay, and ``script`` JavaScript evaluated
    after navigation (for example to seed an age-gate localStorage flag).
    ``cookies`` seeds the browser context with cookies obtained from an earlier
    impersonated request, which clears CloudFront/Cloudflare gates that reject a
    fresh headless browser.
    """
    display_url = show_url or url
    try:
        from playwright.sync_api import sync_playwright  # type: ignore[import-not-found]
    except ImportError:
        return Result.skipped(
            "Needs a browser; install it with: pip install 'doxxx[browser]'",
            url=display_url,
        )

    timeout_ms = int((get_global_timeout() or DEFAULT_TIMEOUT) * 1000)

    try:
        proxy_settings = _proxy_settings()
        with sync_playwright() as playwright:
            launch: dict[str, Any] = {"channel": channel, "headless": headless}
            if proxy_settings:
                launch["proxy"] = proxy_settings
                # WebRTC talks UDP, which ignores the proxy: without this a page
                # can read the real IP of a scan running over Tor.
                launch["args"] = ["--webrtc-ip-handling-policy=disable_non_proxied_udp"]
            browser = playwright.chromium.launch(**launch)
            try:
                context = browser.new_context(user_agent=_CHROME_USER_AGENT)
                if cookies:
                    host = urlparse(url).hostname or ""
                    context.add_cookies(
                        [
                            {"name": name, "value": value, "domain": host, "path": "/"}
                            for name, value in cookies.items()
                        ]
                    )
                page = context.new_page()
                page.set_default_timeout(timeout_ms)
                response = page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
                if script:
                    page.evaluate(script)
                if wait_for:
                    page.wait_for_selector(wait_for, timeout=timeout_ms)
                if wait_ms:
                    page.wait_for_timeout(wait_ms)
                status = response.status if response is not None else 0
                return func(BrowserResponse(status, page.content(), page.url)).update(
                    url=display_url
                )
            finally:
                browser.close()
    except Exception as exc:  # noqa: BLE001 - surface as an error Result, never raise
        # Playwright appends a multi-line call log; the first line says what failed.
        lines = sanitize_proxy_text(str(exc)).splitlines()
        return Result.error(lines[0] if lines else type(exc).__name__, url=display_url)


def _proxy_settings() -> Optional[dict[str, str]]:
    proxy = get_proxy()
    if not proxy:
        return None
    parsed = urlparse(proxy if "://" in proxy else f"http://{proxy}")
    scheme = parsed.scheme.lower()
    if scheme == "socks5h":
        # Chrome only knows "socks5", which already resolves hostnames through
        # the proxy. --tor is socks5h, so without this every Tor scan errors.
        scheme = "socks5"
    elif scheme == "socks4a":
        # Chrome's socks4 resolves hostnames locally: a downgrade would leak DNS.
        raise ValueError("browser transport does not support socks4a proxies; use socks5")
    host = parsed.hostname or ""
    if ":" in host:
        host = f"[{host}]"
    settings = {"server": f"{scheme}://{host}" + (f":{parsed.port}" if parsed.port else "")}
    if parsed.username:
        settings["username"] = unquote(parsed.username)
    if parsed.password:
        settings["password"] = unquote(parsed.password)
    return settings
