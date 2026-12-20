import html
import re
from urllib.parse import quote, urlparse

from doxxx.core.impersonate import impersonate_validate
from doxxx.core.result import Result


def validate_redtube(user: str) -> Result:
    """RedTube member pages live at /users/<name> and redirect to the numeric
    /user/<id> for existing accounts. Unknown names get a 404; a hit is
    confirmed by that redirect plus the handle in the page title."""
    url = f"https://www.redtube.com/users/{quote(user, safe='')}"
    show_url = url

    def process(response):
        if response.status_code == 404:
            return Result.available(url=show_url)
        if response.status_code != 200:
            return Result.error(f"Unexpected status: {response.status_code}", url=show_url)

        user_id = re.match(r"^/user/(\d+)/?$", urlparse(response.url).path)
        title = _title(response.text)
        if user_id and user.lower() in title.lower():
            name = re.split(r"['’]s Videos", title, maxsplit=1, flags=re.IGNORECASE)[0]
            return Result.taken(
                extra={"name": name.strip(), "user_id": user_id.group(1)}, url=show_url
            )

        return Result.error("Profile confirmation not found", url=show_url)

    return impersonate_validate(url, process, show_url=show_url, allow_redirects=True)


def _title(html_text: str) -> str:
    match = re.search(r"<title[^>]*>(.*?)</title>", html_text, re.IGNORECASE | re.DOTALL)
    return html.unescape(re.sub(r"\s+", " ", match.group(1))).strip() if match else ""
