import re
from urllib.parse import quote

from doxxx.core.impersonate import impersonate_validate
from doxxx.core.result import Result


def validate_javdatabase(user: str) -> Result:
    """JAV Database idol pages live at /idols/<slug>/ (slug is usually
    "given-name-family-name"). Unknown slugs get a 404; a hit renders the idol
    page with the name in its <h1 class="idol-name">, which is the confirmation."""
    url = f"https://www.javdatabase.com/idols/{quote(user, safe='')}/"
    show_url = url

    def process(response):
        if response.status_code == 404:
            return Result.available(url=show_url)
        if response.status_code != 200:
            return Result.error(f"Unexpected status: {response.status_code}", url=show_url)

        match = re.search(r'<h1 class="idol-name">(.*?)</h1>', response.text, re.DOTALL)
        if not match:
            return Result.error("Profile confirmation not found", url=show_url)

        name = re.sub(r"\s*-\s*JAV Profile\s*$", "", _clean(match.group(1)), flags=re.IGNORECASE)
        extra = {"name": name} if name else {}
        media = {}
        image = re.search(
            r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', response.text, re.IGNORECASE
        )
        if image:
            media["avatar"] = image.group(1)
        return Result.taken(extra=extra, media=media, url=show_url)

    return impersonate_validate(url, process, show_url=show_url)


def _clean(html_text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html_text)).strip()
