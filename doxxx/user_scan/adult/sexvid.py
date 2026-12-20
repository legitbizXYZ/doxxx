import html
import re
from urllib.parse import quote

from doxxx.core.impersonate import impersonate_validate
from doxxx.core.result import Result


def validate_sexvid(user: str) -> Result:
    """SexVid performer pages live at /pornstars/<name>/ (the /models/ path is
    an alias that redirects there). Unknown names get a clean 404; a hit has the
    name as its <h1>. Index pages share the path (/pornstars/videos/ is "Pornstars
    by videos"), so the <h1> has to match the handle."""
    url = f"https://sexvid.xxx/pornstars/{quote(user, safe='')}/"
    show_url = url

    def process(response):
        if response.status_code == 404:
            return Result.available(url=show_url)
        if response.status_code != 200:
            return Result.error(f"Unexpected status: {response.status_code}", url=show_url)

        name = _heading(response.text)
        if _key(user) and _key(user) == _key(name):
            return Result.taken(extra={"name": name}, url=show_url)

        return Result.error("Profile confirmation not found", url=show_url)

    return impersonate_validate(url, process, show_url=show_url, allow_redirects=True)


def _heading(html_text: str) -> str:
    match = re.search(r"<h1[^>]*>(.*?)</h1>", html_text, re.DOTALL)
    if not match:
        return ""
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", match.group(1)))).strip()


def _key(value: str) -> str:
    return re.sub(r"[\W_]+", "", value).lower()
