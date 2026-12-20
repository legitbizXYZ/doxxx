import sys
import types

import pytest

from doxxx.core import browser
from doxxx.core.result import Result, Status


@pytest.mark.parametrize(
    "proxy, expected",
    [
        # Chrome has no socks5h scheme; its socks5 already resolves DNS remotely.
        ("socks5h://127.0.0.1:9050", {"server": "socks5://127.0.0.1:9050"}),
        ("http://127.0.0.1:8080", {"server": "http://127.0.0.1:8080"}),
        ("http://proxy.example", {"server": "http://proxy.example"}),
        ("http://[::1]:8080", {"server": "http://[::1]:8080"}),
        (
            "http://us%40er:p%3Aw@10.0.0.1:3128",
            {"server": "http://10.0.0.1:3128", "username": "us@er", "password": "p:w"},
        ),
    ],
)
def test_proxy_settings(monkeypatch, proxy, expected):
    monkeypatch.setattr(browser, "get_proxy", lambda: proxy)
    assert browser._proxy_settings() == expected


def test_proxy_settings_refuses_socks4a(monkeypatch):
    """Chrome's socks4 resolves hostnames locally, so a downgrade would leak DNS."""
    monkeypatch.setattr(browser, "get_proxy", lambda: "socks4a://127.0.0.1:9050")
    with pytest.raises(ValueError, match="socks4a"):
        browser._proxy_settings()


def test_proxy_settings_without_proxy(monkeypatch):
    monkeypatch.setattr(browser, "get_proxy", lambda: None)
    assert browser._proxy_settings() is None


@pytest.mark.parametrize("proxy", ["socks5h://127.0.0.1:9050", None])
def test_webrtc_cannot_bypass_the_proxy(monkeypatch, proxy):
    launched = {}

    class _Playwright:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        @property
        def chromium(self):
            return self

        def launch(self, **kwargs):
            launched.update(kwargs)
            raise RuntimeError("stop here\nCall log: noise")

    fake = types.ModuleType("playwright.sync_api")
    fake.sync_playwright = _Playwright  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "playwright", types.ModuleType("playwright"))
    monkeypatch.setitem(sys.modules, "playwright.sync_api", fake)
    monkeypatch.setattr(browser, "get_proxy", lambda: proxy)

    result = browser.browser_validate("https://example.com", lambda response: Result.taken())

    assert result.get_reason() == "stop here"
    blocked = "--webrtc-ip-handling-policy=disable_non_proxied_udp" in launched.get("args", [])
    assert blocked is bool(proxy)


def test_missing_playwright_is_a_skip_not_an_error(monkeypatch):
    monkeypatch.setitem(sys.modules, "playwright", None)
    result = browser.browser_validate("https://example.com", lambda response: Result.taken())
    assert result.status == Status.SKIPPED
    assert "doxxx[browser]" in result.get_reason()
