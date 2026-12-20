import re
from urllib.parse import quote

from doxxx.core.impersonate import impersonate_validate
from doxxx.core.result import Result


def validate_literotica(user: str) -> Result:
    """Literotica author pages live at /authors/<pen name>. Unknown names get a
    404; a hit is a 200 whose og:type is "profile" and whose <h1> is the pen
    name. Stories/followers counters are scraped from the header statistics."""
    url = f"https://www.literotica.com/authors/{quote(user, safe='')}"
    show_url = url

    def process(response):
        if response.status_code == 404:
            return Result.available(url=show_url)
        if response.status_code != 200:
            return Result.error(f"Unexpected status: {response.status_code}", url=show_url)

        og_type = re.search(
            r'property="og:type"[^>]+content="([^"]+)"', response.text, re.IGNORECASE
        )
        heading = re.search(r"<h1[^>]*>(.*?)</h1>", response.text, re.DOTALL)
        name = _clean(heading.group(1)) if heading else ""
        if not (og_type and og_type.group(1) == "profile" and name.lower() == user.lower()):
            return Result.error("Profile confirmation not found", url=show_url)

        extra = {"name": name}
        for number, label in re.findall(
            r'_user_stat__number_[^"]*">([\d,]+)</span>\s*<p[^>]*'
            r'_user_stat__subtitle_[^"]*">([^<]+)</p>',
            response.text,
        ):
            extra[label.strip().lower()] = number
        return Result.taken(extra=extra, url=show_url)

    return impersonate_validate(url, process, show_url=show_url)


def _clean(html_text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html_text)).strip()
