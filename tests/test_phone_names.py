from doxxx.core.phone_names import (
    extract_names_from_html,
    label_names,
    listing_names,
    possible_names,
)
from doxxx.core.result import Result


class _Response:
    status_code = 200
    text = "<h2>Possible Owner</h2><div>John Smith</div>"


def test_label_names_collects_short_labels():
    results = [
        Result.taken(site_name="Nomorobo", extra={"classification": "Telemarketer"}),
        Result.taken(
            site_name="Tellows",
            extra={"caller_types": "Debt collector (12), Robocall (3)"},
        ),
        Result.available(site_name="Spokeo"),
        Result.error("boom", site_name="Broken", extra={"classification": "Ignored"}),
    ]
    names = label_names(results)
    assert [entry["name"] for entry in names] == ["Telemarketer", "Debt collector", "Robocall"]
    assert names[0] == {
        "name": "Telemarketer",
        "source": "Nomorobo",
        "origin": "label",
        "url": "",
        "confidence": "reported",
    }


def test_label_names_deduplicates():
    results = [
        Result.taken(site_name="A", extra={"classification": "Spam"}),
        Result.taken(site_name="B", extra={"assessment": "spam"}),
    ]
    assert [entry["name"] for entry in label_names(results)] == ["Spam"]


def test_extract_names_from_html_follows_markers():
    body = (
        "<h2>Possible Owner</h2><div>John Smith</div>"
        "<h2>Associated Names</h2><div>Jane Doe</div>"
        "<p>Privacy Policy</p>"
    )
    names = extract_names_from_html(body)
    assert "John Smith" in names
    assert "Jane Doe" in names
    assert "Privacy Policy" not in names


def test_extract_names_ignores_unmarked_text():
    assert extract_names_from_html("<div>John Smith</div>") == []


def test_listing_names_fetches_people_search_hits(monkeypatch):
    monkeypatch.setattr(
        "doxxx.core.impersonate.impersonate_request", lambda url, **kwargs: _Response()
    )
    results = [
        Result.taken(site_name="Spokeo", category="People_search", url="https://example.com/1"),
        Result.taken(site_name="NotPeople", category="Dev", url="https://example.com/2"),
        Result.available(site_name="Spokeo", category="People_search", url="https://example.com/3"),
    ]
    names = listing_names(results, max_pages=1)
    assert names == [
        {
            "name": "John Smith",
            "source": "Spokeo",
            "origin": "listing",
            "url": "https://example.com/1",
            "confidence": "unverified",
        }
    ]


def test_possible_names_skips_listings_unless_enabled(monkeypatch):
    def _fail(*args, **kwargs):
        raise AssertionError("listing fetch should not run without opt-in")

    monkeypatch.setattr("doxxx.core.impersonate.impersonate_request", _fail)
    results = [
        Result.taken(site_name="Nomorobo", extra={"classification": "Telemarketer"}),
        Result.taken(site_name="Spokeo", category="People_search", url="https://example.com/1"),
    ]
    names = possible_names(results)
    assert [entry["name"] for entry in names] == ["Telemarketer"]


def test_label_names_splits_only_list_fields():
    results = [Result.taken(site_name="Nomorobo", extra={"classification": "Scam, Inc."})]
    assert [entry["name"] for entry in label_names(results)] == ["Scam, Inc."]


def test_label_names_ignores_carriers_and_page_titles():
    """A carrier or a page heading says nothing about who owns the number."""
    results = [
        Result.taken(site_name="Twilio", extra={"carrier": "T-Mobile USA, Inc."}),
        Result.taken(site_name="Spamcalls", extra={"title": "+12125550143: 12 spam reports"}),
    ]
    assert label_names(results) == []


def test_extract_names_does_not_merge_neighbouring_elements():
    body = "<h2>Possible Relatives</h2><ul><li>John Smith</li><li>Jane <b>Doe</b></li></ul>"
    assert extract_names_from_html(body) == ["John Smith", "Jane Doe"]


def test_extract_names_ignores_script_and_style_bodies():
    body = (
        "<h2>Possible Owner</h2><script>var a = 'Google Analytics';</script>"
        "<style>/* Main Layout */</style><div>John Smith</div>"
    )
    assert extract_names_from_html(body) == ["John Smith"]
