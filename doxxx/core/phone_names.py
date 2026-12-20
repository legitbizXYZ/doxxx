"""Possible names for a phone number.

Two sources, both clearly labelled and never trusted as facts:

* ``label``   - caller/spam labels already reported by reputation modules
  (Nomorobo classification, Tellows caller types, ...).
* ``listing`` - names scraped from people-search listing pages. This is
  opt-in: those pages contain personal data, and the broker modules
  themselves deliberately never read listing contents.
"""

from __future__ import annotations

import html as html_lib
import re
from typing import Any, Iterable

from doxxx.core.result import Result, Status

# Fields that hold a short caller label rather than free-form prose.
_LABEL_KEYS = ("classification", "caller_types", "assessment")
# The only field that holds a list; the others are one label each.
_LIST_KEYS = {"caller_types"}

_MAX_LABEL_NAMES = 25
_MAX_LISTING_PAGES = 5
_MAX_NAMES_PER_PAGE = 10

_LISTING_MARKERS = (
    "possible owner",
    "associated names",
    "possible relatives",
    "also known as",
    "possible associates",
    "names associated",
)

_NAME_RE = re.compile(r"\b([A-Z][a-z]{1,}(?: [A-Z][a-z.'-]{1,}){1,3})\b")
_COUNT_SUFFIX_RE = re.compile(r"\s*\(\d+\)\s*$")
_CODE_RE = re.compile(r"<(script|style)\b.*?</\1\s*>", re.DOTALL | re.IGNORECASE)
_INLINE_TAG_RE = re.compile(r"</?(?:b|strong|em|i|u|mark|font)\b[^>]*>", re.IGNORECASE)
_TAG_RE = re.compile(r"<[^>]+>")

_STOP_NAMES = {
    "privacy policy",
    "terms of service",
    "terms of use",
    "united states",
    "all rights reserved",
    "do not sell",
    "california consumer",
    "consumer privacy",
    "people search",
    "background check",
    "public records",
    "find people",
    "opt out",
    "opt-out",
    "remove my",
    "contact us",
    "about us",
    "social media",
    "customer service",
    "possible owner",
    "associated names",
    "possible relatives",
    "also known",
    "possible associates",
    "names associated",
    "phone number",
    "search results",
    "reverse phone",
    "data broker",
    "more information",
}

# Words that bleed in from the next heading when tags are stripped.
_STOP_WORDS = {
    "possible",
    "owner",
    "associated",
    "names",
    "name",
    "relatives",
    "relative",
    "also",
    "known",
    "aka",
    "privacy",
    "policy",
    "terms",
    "service",
    "use",
    "united",
    "states",
    "contact",
    "about",
    "search",
    "results",
    "record",
    "records",
}


def _trim_candidate(name: str) -> str:
    tokens = name.split()
    while tokens and tokens[-1].casefold() in _STOP_WORDS:
        tokens.pop()
    while tokens and tokens[0].casefold() in _STOP_WORDS:
        tokens.pop(0)
    return " ".join(tokens)


def _clean(value: Any) -> str:
    return " ".join(html_lib.unescape(str(value)).split())


def label_names(results: Iterable[Result]) -> list[dict[str, str]]:
    """Caller/spam labels already present in reputation hits."""
    entries: list[dict[str, str]] = []
    seen: set[str] = set()
    for result in results:
        if result.status != Status.TAKEN:
            continue
        for key in _LABEL_KEYS:
            value = (result.extra or {}).get(key)
            if not value:
                continue
            parts = re.split(r"[,/|]", str(value)) if key in _LIST_KEYS else [str(value)]
            for part in parts:
                name = _COUNT_SUFFIX_RE.sub("", _clean(part)).strip()
                if len(name) < 2 or len(name) > 60:
                    continue
                folded = name.casefold()
                if folded in seen:
                    continue
                seen.add(folded)
                entries.append(
                    {
                        "name": name,
                        "source": result.site_name or "unknown",
                        "origin": "label",
                        "url": result.url or "",
                        "confidence": "reported",
                    }
                )
                if len(entries) >= _MAX_LABEL_NAMES:
                    return entries
    return entries


def _visible_text(body: str) -> str:
    """Page text with one line per element, so neighbouring names stay apart."""
    text = _INLINE_TAG_RE.sub(" ", _CODE_RE.sub("\n", body))
    text = html_lib.unescape(_TAG_RE.sub("\n", text))
    lines = (" ".join(line.split()) for line in text.splitlines())
    return "\n".join(line for line in lines if line)


def extract_names_from_html(body: str, limit: int = _MAX_NAMES_PER_PAGE) -> list[str]:
    """Pull name-looking strings that follow known people-search markers."""
    text = _visible_text(body)
    names: list[str] = []
    seen: set[str] = set()

    for marker in _LISTING_MARKERS:
        for found in re.finditer(re.escape(marker), text, re.IGNORECASE):
            if len(names) >= limit:
                return names
            window = text[found.end(): found.end() + 400]
            for match in _NAME_RE.finditer(window):
                name = _trim_candidate(match.group(1).strip())
                if len(name.split()) < 2:
                    continue
                folded = name.casefold()
                if folded in seen or folded in _STOP_NAMES:
                    continue
                seen.add(folded)
                names.append(name)
                if len(names) >= limit:
                    return names
    return names


def listing_names(
    results: Iterable[Result], *, max_pages: int = _MAX_LISTING_PAGES
) -> list[dict[str, str]]:
    """Fetch people-search listings and extract names (opt-in, unverified)."""
    from doxxx.core.impersonate import impersonate_request

    entries: list[dict[str, str]] = []
    seen: set[str] = set()
    pages = 0

    for result in results:
        if pages >= max_pages:
            break
        if result.status != Status.TAKEN or not result.url:
            continue
        if "people" not in (result.category or "").lower():
            continue

        pages += 1
        try:
            response = impersonate_request(result.url)
        except Exception:
            continue
        if getattr(response, "status_code", 0) != 200:
            continue

        for name in extract_names_from_html(getattr(response, "text", "") or ""):
            folded = name.casefold()
            if folded in seen:
                continue
            seen.add(folded)
            entries.append(
                {
                    "name": name,
                    "source": result.site_name or "people search",
                    "origin": "listing",
                    "url": result.url,
                    "confidence": "unverified",
                }
            )
    return entries


def possible_names(
    results: Iterable[Result],
    *,
    include_listings: bool = False,
    max_pages: int = _MAX_LISTING_PAGES,
) -> list[dict[str, str]]:
    """Aggregate caller labels, plus listing names when explicitly enabled."""
    results = list(results)
    entries = label_names(results)
    if include_listings:
        seen = {entry["name"].casefold() for entry in entries}
        for entry in listing_names(results, max_pages=max_pages):
            if entry["name"].casefold() not in seen:
                entries.append(entry)
    return entries
