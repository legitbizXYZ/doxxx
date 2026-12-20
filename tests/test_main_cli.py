"""End-to-end behaviour of ``doxxx.__main__.main`` with every network call stubbed."""

import sys

import pytest

import doxxx.__main__ as cli
from doxxx.core.result import Result


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(cli, "check_for_updates", lambda: None)


def run(monkeypatch, *argv):
    monkeypatch.setattr(sys, "argv", ["doxxx", *argv])
    cli.main()


def record_targets(monkeypatch):
    scanned = []
    monkeypatch.setattr(
        cli, "run_user_module", lambda modules, target, config: scanned.append(target) or []
    )
    return scanned


def test_no_banner_scan_reaches_the_end_of_the_run(monkeypatch, capsys):
    record_targets(monkeypatch)

    run(monkeypatch, "someuser", "-m", "github", "--no-banner")

    assert "scan complete" in capsys.readouterr().out


def test_waf_notice_renders_after_a_blocked_scan(monkeypatch, capsys):
    monkeypatch.setattr(
        cli,
        "run_user_module",
        lambda modules, target, config: [Result.error("Unexpected response status 403")],
    )

    run(monkeypatch, "someuser", "-m", "github", "--no-banner")

    assert "--use-proxies" in capsys.readouterr().out


def test_a_failed_self_update_is_not_reported_as_success(monkeypatch, capsys):
    monkeypatch.setattr(cli, "update_self", lambda: False)

    with pytest.raises(SystemExit) as exc:
        run(monkeypatch, "-U")

    assert exc.value.code == 1
    assert "Update successful" not in capsys.readouterr().out


def test_a_malformed_pattern_is_a_clean_error(monkeypatch, capsys):
    record_targets(monkeypatch)

    with pytest.raises(SystemExit) as exc:
        run(monkeypatch, "john[abc", "-m", "github", "--no-banner")

    assert exc.value.code == 1
    assert 'Missing "]"' in capsys.readouterr().out


def test_a_pattern_that_expands_to_nothing_is_reported(monkeypatch, capsys):
    scanned = record_targets(monkeypatch)

    with pytest.raises(SystemExit) as exc:
        run(monkeypatch, "john[z-a]", "-m", "github", "--no-banner")

    assert exc.value.code == 1
    assert scanned == []
    assert "expands to no targets" in capsys.readouterr().out


def test_bad_lines_in_a_username_file_are_skipped_not_fatal(tmp_path, monkeypatch, capsys):
    usernames = tmp_path / "users.txt"
    usernames.write_text("good\nclan]tag\n   # indented comment\n")
    scanned = record_targets(monkeypatch)

    run(monkeypatch, "-uf", str(usernames), "-m", "github", "--no-banner")

    assert scanned == ["good"]
    assert "clan]tag" in capsys.readouterr().out


def test_csv_export_creates_missing_directories(tmp_path, monkeypatch):
    out = tmp_path / "nested" / "dir" / "report.csv"
    monkeypatch.setattr(
        cli,
        "run_user_module",
        lambda modules, target, config: [
            Result.taken(site_name="Github", username=target, category="Dev")
        ],
    )

    run(monkeypatch, "someuser", "-m", "github", "--no-banner", "-o", str(out))

    assert out.read_text(encoding="utf-8").startswith("username,")


def test_piped_output_carries_no_escape_codes(monkeypatch, capsys):
    """AGENTS.md house style: NO_COLOR and piped output must stay plain."""
    with pytest.raises(SystemExit):
        run(monkeypatch, "-e", "not-an-email", "--no-banner")

    out = capsys.readouterr().out
    assert "Invalid email format" in out
    assert "\x1b[" not in out


def test_hudson_findings_are_exported(tmp_path, monkeypatch):
    import json

    out = tmp_path / "hudson.json"
    monkeypatch.setattr(
        cli,
        "run_hudson_scan",
        lambda target, is_email=False: [
            Result.taken(
                site_name="Hudson Rock",
                username=target,
                category="Infostealer",
                extra={"stealer_family": "RedLine"},
            )
        ],
    )

    run(monkeypatch, "someuser", "--hudson", "--no-banner", "-o", str(out))

    data = json.loads(out.read_text(encoding="utf-8"))
    assert data[0]["extra"]["stealer_family"] == "RedLine"
    assert data[0]["username"] == "someuser"


def test_possible_names_cannot_inject_rich_markup(monkeypatch, capsys):
    """Caller labels come from remote pages; a stray tag used to crash the run."""
    monkeypatch.setattr(
        cli,
        "run_phone_module_batch",
        lambda modules, target, config: [
            Result.taken(site_name="Nomorobo", extra={"classification": "Scam [/likely]"})
        ],
    )

    run(monkeypatch, "-ph", "+12125550143", "-m", "nomorobo", "--no-banner")

    out = capsys.readouterr().out
    assert "Scam [/likely]" in out
    assert "scan complete" in out


def test_dependency_skips_are_not_reported_as_loud_modules(monkeypatch, capsys):
    monkeypatch.setattr(
        cli,
        "run_user_module",
        lambda modules, target, config: [
            Result.skipped("Needs a browser", site_name="Beeg"),
            Result.skipped(site_name="Noisy"),
        ],
    )

    run(monkeypatch, "someuser", "-m", "github", "--no-banner")

    assert "1 loud module(s) skipped" in capsys.readouterr().out
