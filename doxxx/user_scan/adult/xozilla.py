import html
import re
from urllib.parse import quote

from doxxx.core.impersonate import impersonate_validate
from doxxx.core.result import Result


def validate_xozilla(user: str) -> Result:
    """Xozilla model pages live at /models/<name>/. Unknown names get a clean
    404; a hit renders "<Name>'s New Videos" in its <h1>, which has to match the
    handle."""
    url = f"https://www.xozilla.com/models/{quote(user, safe='')}/"
    show_url = url

    def process(response):
        if response.status_code == 404:
            return Result.available(url=show_url)
        if response.status_code != 200:
            return Result.error(f"Unexpected status: {response.status_code}", url=show_url)

        name = re.sub(r"['’]s\s+New Videos$", "", _heading(response.text), flags=re.IGNORECASE)
        if _key(user) and _key(user) == _key(name):
            return Result.taken(extra={"name": name}, url=show_url)

        return Result.error("Profile confirmation not found", url=show_url)

    return impersonate_validate(url, process, show_url=show_url)


def _heading(html_text: str) -> str:
    match = re.search(r"<h1[^>]*>(.*?)</h1>", html_text, re.DOTALL)
    if not match:
        return ""
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", match.group(1)))).strip()


def _key(value: str) -> str:
    return re.sub(r"[\W_]+", "", value).lower()
