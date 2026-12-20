import io
import json
import subprocess
import sys

import pytest

from doxxx.bridge import protocol, scanner
from doxxx.bridge.scanner import (
    _fit_payload,
    clean_selection,
    configure_route,
    resolve_target,
    result_payload,
    scan,
)
from doxxx.core.proxy import get_proxy, set_proxy_manager
from doxxx.core.result import Result


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("johndoe", "username"),
        ("john@example.com", "email"),
        ("+1 (212) 555-0143", "phone"),
        ("212-555-0143", "phone"),
        ("a.b-c_d", "username"),
    ],
)
def test_resolve_target_detects_kind(raw, expected):
    assert resolve_target(raw, "auto", "US")[0] == expected


@pytest.mark.parametrize(
    "raw, expected",
    [
        ('"johndoe", she wrote', '"johndoe", she wrote'),  # only paired quotes unwrap
        ('"johndoe"', "johndoe"),
        ("<john@example.com>", "john@example.com"),
        ("+12125550143.", "+12125550143"),
        ("  john   doe  ", "john doe"),
        ("(212) 555-0143", "(212) 555-0143"),
    ],
)
def test_clean_selection(raw, expected):
    assert clean_selection(raw) == expected


def test_protocol_roundtrip():
    buffer = io.BytesIO()
    protocol.write_message(buffer, {"type": "progress", "hits": [{"site_name": "GitHub"}]})
    buffer.seek(0)
    assert protocol.read_message(buffer) == {
        "type": "progress",
        "hits": [{"site_name": "GitHub"}],
    }
    assert protocol.read_message(buffer) is None


def test_result_payload():
    result = Result.taken(
        site_name="Github",
        username="torvalds",
        category="Dev",
        url="https://github.com/torvalds",
        extra={"followers": 1},
    )
    payload = result_payload(result)
    assert payload["status"] == "Found"
    assert payload["site_name"] == "Github"
    assert payload["url"] == "https://github.com/torvalds"
    assert payload["extra"] == {"followers": 1}


def test_fit_payload_shrinks_hits():
    hits = [
        {
            "site_name": f"site{i}",
            "category": "Dev",
            "url": f"https://example.com/{i}",
            "status": "Found",
            "reason": "x" * 200,
            "extra": {"about": "y" * 500},
            "media": {"avatar": "https://example.com/a.png"},
        }
        for i in range(50)
    ]
    payload = {"type": "progress", "hits": hits}
    limit = 4000
    fitted = _fit_payload(payload, limit)
    assert fitted["truncated"] is True
    assert len(json.dumps(fitted).encode()) <= limit
    assert fitted["hits"], "identity fields should survive"
    assert "media" not in fitted["hits"][0]


def test_scan_rejects_invalid_phone_without_scanning():
    emitted = []
    with pytest.raises(ValueError, match="not a valid phone number"):
        scan({"target": "123", "kind": "phone"}, emitted.append)
    assert emitted == []


def test_scan_rejects_unknown_kind():
    with pytest.raises(ValueError, match="Unknown kind"):
        scan({"target": "johndoe", "kind": "fax"}, lambda message: None)


@pytest.mark.parametrize(
    "raw, kind, target",
    [
        ("@johndoe", "username", "johndoe"),
        ("“johndoe”", "username", "johndoe"),
        ('"johndoe",', "username", "johndoe"),
        ("(johndoe)", "username", "johndoe"),
        ("2026-12-20", "username", "2026-12-20"),
        ("192.168.100.200", "username", "192.168.100.200"),
        ("(212) 555-0143", "phone", "+12125550143"),
    ],
)
def test_resolve_target_matches_the_cli(raw, kind, target):
    assert resolve_target(raw, "auto", "US") == (kind, target)


def test_resolve_target_rejects_prose():
    """A mis-selected paragraph must not be sent to thousands of sites."""
    with pytest.raises(ValueError, match="doesn't look like a username"):
        resolve_target("He said that the quick brown fox went home", "auto", "US")


def test_resolve_target_rejects_malformed_email():
    with pytest.raises(ValueError, match="not a valid email"):
        resolve_target("john@exa_mple..com", "email", "US")


def test_lone_surrogates_do_not_break_the_stream():
    buffer = io.BytesIO()
    protocol.write_message(buffer, {"hits": [{"bio": "cut emoji \ud83d"}]})
    buffer.seek(0)
    assert protocol.read_message(buffer) == {"hits": [{"bio": "cut emoji ?"}]}


def test_fit_payload_shrinks_error_details():
    payload = {"type": "done", "error_details": [{"site_name": "x", "reason": "r" * 6000}] * 200}
    fitted = _fit_payload(payload, 100_000)
    assert len(protocol.encode_message(fitted)) <= 100_000
    assert fitted["error_details"][0]["site_name"] == "x"


def _fake_scan(monkeypatch, tmp_path, results):
    category = tmp_path / "dev"
    category.mkdir()
    for index in range(len(results)):
        (category / f"site{index}.py").write_text("")
    monkeypatch.setattr(scanner, "_categories", lambda kind, no_nsfw: {"dev": category})
    monkeypatch.setattr(scanner, "_run_category", lambda *args: results)
    emitted = []
    scan({"id": "1", "target": "@johndoe"}, emitted.append)
    return emitted


def test_scan_streams_and_reports_skipped_modules_separately(monkeypatch, tmp_path):
    emitted = _fake_scan(
        monkeypatch,
        tmp_path,
        [
            Result.taken(site_name="A", url="https://a.example/johndoe"),
            Result.skipped(site_name="B"),
            Result.error("blocked", site_name="C"),
        ],
    )
    assert [message["type"] for message in emitted] == ["started", "progress", "done"]
    assert emitted[0]["target"] == "johndoe"
    assert emitted[0]["total_modules"] == 3
    assert emitted[1]["scanned_modules"] == 2
    assert emitted[2]["summary"]["scanned_modules"] == 2
    assert emitted[2]["summary"]["skipped_modules"] == 1
    assert emitted[2]["summary"]["error_count"] == 1


def test_stray_prints_never_reach_the_protocol_stream():
    """A module thread that outlives its timeout may print at any moment."""
    request = protocol.encode_message({"id": "1", "action": "ping"})
    code = (
        "from doxxx.bridge import native_host as h\n"
        "real = h._handle\n"
        "def noisy(request):\n"
        "    print('stray output')\n"
        "    real(request)\n"
        "h._handle = noisy\n"
        "h.main()\n"
    )
    done = subprocess.run(
        [sys.executable, "-c", code], input=request, capture_output=True, timeout=60
    )
    reply = protocol.read_message(io.BytesIO(done.stdout))
    assert reply is not None and reply["type"] == "pong"


def test_non_object_request_gets_an_error_reply():
    request = protocol.encode_message(["not", "an", "object"])  # type: ignore[arg-type]
    done = subprocess.run(
        [sys.executable, "-m", "doxxx.bridge.native_host"],
        input=request,
        capture_output=True,
        timeout=60,
    )
    reply = protocol.read_message(io.BytesIO(done.stdout))
    assert reply is not None and reply["type"] == "error"


@pytest.fixture
def restore_route():
    yield
    set_proxy_manager()


def test_route_tor_refuses_to_scan_when_tor_is_down(monkeypatch, restore_route):
    def refuse(address, timeout):
        raise ConnectionRefusedError

    monkeypatch.setattr(scanner.socket, "create_connection", refuse)
    emitted = []
    with pytest.raises(ValueError, match="Tor isn't running on 127.0.0.1:9050"):
        scan({"target": "johndoe", "options": {"route": "tor"}}, emitted.append)
    assert emitted == []


def test_route_saved_refuses_an_empty_pool(monkeypatch, tmp_path, restore_route):
    monkeypatch.setenv("DOXX_PROXIES_FILE", str(tmp_path / "none.txt"))
    with pytest.raises(ValueError, match="saved proxy pool is empty"):
        scan({"target": "johndoe", "options": {"route": "saved"}}, lambda message: None)


def test_unknown_route_is_rejected(restore_route):
    with pytest.raises(ValueError, match="Unknown route"):
        scan({"target": "johndoe", "options": {"route": "vpn"}}, lambda message: None)


def test_routes_select_the_proxy(monkeypatch, tmp_path, restore_route):
    class _Socket:
        def close(self):
            pass

    monkeypatch.setattr(scanner.socket, "create_connection", lambda address, timeout: _Socket())
    pool = tmp_path / "proxies.txt"
    pool.write_text("http://10.0.0.1:8080\nhttp://10.0.0.2:8080\n")
    monkeypatch.setenv("DOXX_PROXIES_FILE", str(pool))

    assert configure_route("tor") == "tor"
    assert get_proxy() == "socks5h://127.0.0.1:9050"
    assert configure_route("saved") == "proxy ×2"
    assert get_proxy() in ("http://10.0.0.1:8080", "http://10.0.0.2:8080")
    assert configure_route("direct") == "direct"
    assert get_proxy() is None
