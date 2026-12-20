import re
from urllib.parse import quote

from doxxx.core.impersonate import impersonate_validate
from doxxx.core.result import Result


def validate_porntrex(user: str) -> Result:
    """PornTrex model profiles live under /models/<name>/ (the /users/ tree is
    a separate, non-public member namespace). A missing model is a clean 404;
    an existing one renders a model page whose canonical URL and <h1> carry the
    handle, so both are checked before calling it a hit."""
    url = f"https://www.porntrex.com/models/{quote(user, safe='')}/"
    show_url = url

    def process(response):
        if response.status_code == 404:
            return Result.available(url=show_url)
        if response.status_code != 200:
            return Result.error(f"Unexpected status: {response.status_code}", url=show_url)

        name = _heading(response.text)
        canonical = _canonical(response.text)
        if name and (
            _norm(user) in _norm(name)
            or (canonical and f"/models/{quote(user.lower(), safe='')}/" in canonical)
        ):
            return Result.taken(extra={"name": name}, url=show_url)

        return Result.error("Profile confirmation not found", url=show_url)

    return impersonate_validate(url, process, show_url=show_url)


def _heading(html_text: str) -> str:
    match = re.search(r"<h1[^>]*>(.*?)</h1>", html_text, re.DOTALL)
    if not match:
        return ""
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", match.group(1))).strip()


def _canonical(html_text: str) -> str:
    match = re.search(
        r'<link[^>]+rel="canonical"[^>]+href="([^"]+)"', html_text, re.IGNORECASE
    )
    return match.group(1).lower() if match else ""


def _norm(value: str) -> str:
    return re.sub(r"[\s_-]+", " ", value).strip().lower()
