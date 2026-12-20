import re
from urllib.parse import quote

from doxxx.core.impersonate import impersonate_validate
from doxxx.core.result import Result


def validate_fapello(user: str) -> Result:
    """Fapello creator pages live at /<name>/. Unknown names get a dedicated
    404 page; a hit is a 200 whose <title> follows the "<names> Nude Leaks -
    Fapello" pattern. The title names can differ from the URL slug (aliases,
    numeric suffixes), so the pattern - not the slug - is the confirmation."""
    url = f"https://fapello.com/{quote(user, safe='')}/"
    show_url = url

    def process(response):
        if response.status_code == 404:
            return Result.available(url=show_url)
        if response.status_code != 200:
            return Result.error(f"Unexpected status: {response.status_code}", url=show_url)

        title = _title(response.text)
        match = re.match(r"^(.*?)\s+Nude Leaks\s*-\s*Fapello$", title, re.IGNORECASE)
        if match and match.group(1).strip():
            return Result.taken(extra={"name": match.group(1).strip()}, url=show_url)

        return Result.error("Profile confirmation not found", url=show_url)

    return impersonate_validate(url, process, show_url=show_url)


def _title(html_text: str) -> str:
    match = re.search(r"<title[^>]*>(.*?)</title>", html_text, re.IGNORECASE | re.DOTALL)
    return re.sub(r"\s+", " ", match.group(1)).strip() if match else ""
