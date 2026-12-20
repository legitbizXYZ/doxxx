import html
import json
import re
from urllib.parse import quote, urlparse

from doxxx.core.impersonate import impersonate_validate
from doxxx.core.result import Result


def validate_cam4(user: str) -> Result:
    """CAM4 performer pages resolve from /<name> to /u/<name>; that redirect
    only happens for existing accounts, and a missing one is a clean 404. The
    /u/ path is therefore the confirmation, with the display name read from the
    server-rendered <title>. A bot wall or age gate (200 without the redirect)
    reports an error instead of a verdict."""
    url = f"https://www.cam4.com/{quote(user, safe='')}"
    show_url = url

    def process(response):
        if response.status_code == 404:
            return Result.available(url=show_url)
        if response.status_code != 200:
            return Result.error(f"Unexpected status: {response.status_code}", url=show_url)

        if not re.match(r"^/u/[^/]+/?$", urlparse(response.url).path, re.IGNORECASE):
            return Result.error("Profile confirmation not found", url=show_url)

        extra = {}
        title = _title(response.text)
        name = re.split(r"['’]s Live Cam", title, maxsplit=1, flags=re.IGNORECASE)[0].strip()
        if name:
            extra["name"] = name

        media = {}
        avatar = re.search(r'"avatar":"((?:[^"\\]|\\.)*)"', response.text)
        if avatar:
            try:
                media["avatar"] = json.loads(f'"{avatar.group(1)}"')
            except json.JSONDecodeError:
                pass

        return Result.taken(extra=extra, media=media, url=show_url)

    return impersonate_validate(url, process, show_url=show_url, allow_redirects=True)


def _title(html_text: str) -> str:
    match = re.search(r"<title[^>]*>(.*?)</title>", html_text, re.IGNORECASE | re.DOTALL)
    return html.unescape(re.sub(r"\s+", " ", match.group(1))).strip() if match else ""
