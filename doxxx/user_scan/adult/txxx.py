import re
from urllib.parse import quote

from doxxx.core.browser import browser_validate
from doxxx.core.result import Result


def validate_txxx(user: str) -> Result:
    """TXXX model pages are client-rendered at /models/<name>/, so the page is
    rendered in a browser. An unknown model gets a "404 - Not Found" title; a
    hit renders the model page with the handle in its <h1>."""
    url = f"https://txxx.com/models/{quote(user, safe='')}/"
    show_url = url

    def process(response):
        if response.status_code != 200:
            return Result.error(f"Unexpected status: {response.status_code}", url=show_url)

        title = _title(response.text)
        if re.search(r"\b404\b", title) or "not found" in title.lower():
            return Result.available(url=show_url)

        heading = re.search(r"<h1[^>]*>(.*?)</h1>", response.text, re.DOTALL)
        name = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", heading.group(1))).strip() if heading else ""
        if name and _norm(user) in _norm(name):
            name = re.sub(r"\s+free pornstar videos\s*$", "", name, flags=re.IGNORECASE)
            return Result.taken(extra={"name": name}, url=show_url)

        return Result.error("Profile confirmation not found", url=show_url)

    return browser_validate(url, process, show_url=show_url, wait_ms=4000)


def _title(html_text: str) -> str:
    match = re.search(r"<title[^>]*>(.*?)</title>", html_text, re.IGNORECASE | re.DOTALL)
    return re.sub(r"\s+", " ", match.group(1)).strip() if match else ""


def _norm(value: str) -> str:
    return re.sub(r"[\s_-]+", " ", value).strip().lower()
