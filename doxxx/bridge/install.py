"""``doxxx-bridge install``: let a browser launch the bridge.

Chromium browsers only start native messaging hosts that are described by a
manifest in a per-browser location (a directory on macOS and Linux, a registry
key on Windows). The manifest names the executable and the one extension that
may talk to it.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import sys

from doxxx.cli.help_formatter import ResearchNoirArgumentParser
from doxxx.cli.theme import print_status_line

HOST_NAME = "com.doxxx.bridge"

# browser: (macOS Application Support dir, Linux config dir, Windows vendor key)
BROWSERS: dict[str, tuple[str, str, str]] = {
    "chrome": ("Google/Chrome", "google-chrome", r"Google\Chrome"),
    "chromium": ("Chromium", "chromium", "Chromium"),
    "brave": (
        "BraveSoftware/Brave-Browser",
        "BraveSoftware/Brave-Browser",
        r"BraveSoftware\Brave-Browser",
    ),
    "edge": ("Microsoft Edge", "microsoft-edge", r"Microsoft\Edge"),
    "vivaldi": ("Vivaldi", "vivaldi", "Vivaldi"),
}


def _extension_id(value: str) -> str:
    if not re.fullmatch(r"[a-p]{32}", value):
        raise argparse.ArgumentTypeError(
            f"'{value}' doesn't look like an extension ID (32 letters a-p); "
            "copy it from the extension's settings page"
        )
    return value


def _executable(candidate: str) -> str | None:
    # Windows launchers drop ".exe" from argv[0], and shutil.which only adds it
    # back for paths on Python 3.12+.
    for name in (candidate, f"{candidate}.exe") if sys.platform == "win32" else (candidate,):
        found = shutil.which(name)
        if found:
            # Symlinks stay unresolved: package managers repoint them on upgrade.
            return os.path.abspath(found)
    return None


def bridge_executable() -> str:
    """Absolute path of the ``doxxx-bridge`` the browser should launch."""
    override = os.environ.get("DOXXX_BRIDGE")
    if override:
        found = _executable(override)
        if not found:
            raise FileNotFoundError(f"DOXXX_BRIDGE is not an executable file: {override}")
        return found

    candidates = [str(Path(sys.executable).with_name("doxxx-bridge")), "doxxx-bridge"]
    if Path(sys.argv[0]).stem == "doxxx-bridge":
        candidates.insert(0, sys.argv[0])
    for candidate in candidates:
        found = _executable(candidate)
        if found:
            return found
    raise FileNotFoundError("doxxx-bridge is not installed; reinstall doxxx and try again")


def _manifest_dir(browser: str) -> Path:
    mac, linux, _ = BROWSERS[browser]
    if sys.platform == "darwin":
        return Path.home() / "Library/Application Support" / mac / "NativeMessagingHosts"
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData/Local")
        return Path(base) / "doxxx" / browser
    config = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(config) / linux / "NativeMessagingHosts"


def install_host(extension_id: str, browser: str = "chrome") -> Path:
    """Write (and on Windows register) the host manifest; returns its path."""
    manifest = {
        "name": HOST_NAME,
        "description": "doxxx local OSINT bridge",
        "path": bridge_executable(),
        "type": "stdio",
        "allowed_origins": [f"chrome-extension://{extension_id}/"],
    }
    path = _manifest_dir(browser) / f"{HOST_NAME}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    if sys.platform == "win32":
        import winreg

        key_path = rf"Software\{BROWSERS[browser][2]}\NativeMessagingHosts\{HOST_NAME}"
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            winreg.SetValueEx(key, "", 0, winreg.REG_SZ, str(path))
    return path


def build_parser() -> argparse.ArgumentParser:
    parser = ResearchNoirArgumentParser(
        prog="doxxx-bridge",
        description="Native messaging host for the doxxx browser extension. "
        "The browser launches it; you only run the installer.",
        examples=[
            ("doxxx-bridge install <extension-id>", "Register the bridge with Chrome"),
            ("doxxx-bridge install <extension-id> brave", "Register it with another browser"),
        ],
    )
    commands = parser.add_subparsers(dest="command", title="commands", required=True)
    install = commands.add_parser(
        "install", help="Register the bridge with a browser", show_banner=False
    )
    install.add_argument(
        "extension_id", type=_extension_id, help="ID shown on the extension's settings page"
    )
    install.add_argument(
        "browser", nargs="?", default="chrome", choices=list(BROWSERS), help="Default: chrome"
    )
    return parser


def run(argv: list[str]) -> int:
    args = build_parser().parse_args(argv)
    try:
        path = install_host(args.extension_id, args.browser)
    except OSError as exc:
        print_status_line("error", f"Could not register the bridge: {exc}")
        return 1
    print_status_line("ok", f"Bridge registered with {args.browser} → {path}")
    print_status_line("info", "Open the extension's settings and press Test bridge.")
    return 0
