import re
from urllib.parse import quote

from doxxx.core.impersonate import impersonate_validate
from doxxx.core.result import Result


def validate_ehentai(user: str) -> Result:
    """E-Hentai uploader pages live at /uploader/<name>. They always return
    200: an unknown uploader renders the site shell with an explicit
    "No hits found", while a real one lists gallery rows (<td class="gl1c">).
    The explicit empty marker is required so a blocked or error page is never
    mistaken for either verdict."""
    url = f"https://e-hentai.org/uploader/{quote(user, safe='')}"
    show_url = url

    def process(response):
        if response.status_code != 200:
            return Result.error(f"Unexpected status: {response.status_code}", url=show_url)

        text = response.text
        if "No hits found" in text:
            return Result.available(url=show_url)

        galleries = len(re.findall(r'<td class="gl1c', text))
        if galleries or f"/uploader/{quote(user, safe='')}" in text:
            extra = {"galleries": str(galleries)} if galleries else {}
            return Result.taken(extra=extra, url=show_url)

        return Result.error("Unexpected uploader page", url=show_url)

    return impersonate_validate(url, process, show_url=show_url)
