import re
from urllib.parse import quote

from doxxx.core.browser import browser_validate
from doxxx.core.result import Result


def validate_beeg(user: str) -> Result:
    """Beeg model pages are client-rendered at /<Name>, so the page is rendered
    in a browser. An unknown name renders an explicit "No Page" screen; a real
    one has a "<Name> | Beeg" title and the model's counters, which are scraped
    from the rendered page."""
    url = f"https://beeg.com/{quote(user, safe='')}"
    show_url = url

    def process(response):
        if response.status_code != 200:
            return Result.error(f"Unexpected status: {response.status_code}", url=show_url)

        text = _text(response.text)
        title = _title(response.text)
        match = re.match(r"^(.*?)\s*\|\s*Beeg$", title, re.IGNORECASE)
        if "No Page" in text and not match:
            return Result.available(url=show_url)
        if not match:
            return Result.error("Profile confirmation not found", url=show_url)

        extra = {"name": match.group(1).strip()}
        for value, label in re.findall(r"([\d.,]+[KM]?)\s+(Followers|Following|Videos|Photos)", text):
            extra[label.lower()] = value
        return Result.taken(extra=extra, url=show_url)

    return browser_validate(url, process, show_url=show_url, wait_ms=4000)


def _text(html_text: str) -> str:
    without_code = re.sub(r"<script.*?</script>|<style.*?</style>", " ", html_text, flags=re.DOTALL | re.IGNORECASE)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", without_code)).strip()


def _title(html_text: str) -> str:
    match = re.search(r"<title[^>]*>(.*?)</title>", html_text, re.IGNORECASE | re.DOTALL)
    return re.sub(r"\s+", " ", match.group(1)).strip() if match else ""
