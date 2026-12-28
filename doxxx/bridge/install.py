"""``doxxx-bridge install`` and ``uninstall``: let a browser launch the bridge.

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
# The extension as published on the Chrome Web Store. Every Chromium browser that
# installs from the store sees this ID; unpacked builds get their own.
EXTENSION_ID = "kjicfaknpcanlhbifmogmcoaocipeggk"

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


def _local_app_data() -> Path:
    return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData/Local")


def _profile_dir(browser: str) -> Path:
    """The folder the browser itself creates for this user."""
    mac, linux, vendor = BROWSERS[browser]
    if sys.platform == "darwin":
        return Path.home() / "Library/Application Support" / mac
    if sys.platform == "win32":
        return _local_app_data().joinpath(*vendor.split("\\"), "User Data")
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / linux


def _manifest_dir(browser: str) -> Path:
    if sys.platform == "win32":
        return _local_app_data() / "doxxx" / browser
    return _profile_dir(browser) / "NativeMessagingHosts"


def _registry_key(browser: str) -> str:
    return rf"Software\{BROWSERS[browser][2]}\NativeMessagingHosts\{HOST_NAME}"


def _in_registry(browser: str) -> bool:
    if sys.platform != "win32":
        return False
    import winreg

    for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            with winreg.OpenKey(root, rf"Software\{BROWSERS[browser][2]}"):
                return True
        except OSError:
            continue
    return False


def detected_browsers() -> list[str]:
    """Supported browsers that look installed for this user."""
    return [name for name in BROWSERS if _profile_dir(name).is_dir() or _in_registry(name)]


def install_host(extension_id: str = EXTENSION_ID, browser: str = "chrome") -> Path:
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

        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, _registry_key(browser)) as key:
            winreg.SetValueEx(key, "", 0, winreg.REG_SZ, str(path))
    return path


def uninstall_host(browser: str) -> bool:
    """Remove this installation's registration; another one's is left alone."""
    path = _manifest_dir(browser) / f"{HOST_NAME}.json"
    if sys.platform == "win32":
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _registry_key(browser)) as key:
                path = Path(winreg.QueryValueEx(key, "")[0])
        except OSError:
            return False
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    if not isinstance(manifest, dict) or manifest.get("path") != bridge_executable():
        return False

    if sys.platform == "win32":
        import winreg

        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, _registry_key(browser))
    path.unlink()
    return True


def build_parser() -> argparse.ArgumentParser:
    parser = ResearchNoirArgumentParser(
        prog="doxxx-bridge",
        description="Native messaging host for the doxxx browser extension. "
        "The browser launches it; you only run the installer.",
        examples=[
            ("doxxx-bridge install", "Register the bridge with Chrome"),
            ("doxxx-bridge install --detected", "Register it with every browser found"),
            ("doxxx-bridge install <extension-id> brave", "Unpacked extension, another browser"),
            ("doxxx-bridge uninstall", "Remove this installation's registrations"),
        ],
    )
    commands = parser.add_subparsers(dest="command", title="commands", required=True)
    install = commands.add_parser(
        "install", help="Register the bridge with a browser", show_banner=False
    )
    install.add_argument(
        "extension_id",
        nargs="?",
        type=_extension_id,
        default=EXTENSION_ID,
        help="ID shown on the extension's settings page (default: the Chrome Web Store version)",
    )
    install.add_argument(
        "browser", nargs="?", choices=list(BROWSERS), help="Default: chrome"
    )
    install.add_argument(
        "--detected", action="store_true", help="Register with every supported browser found"
    )
    commands.add_parser(
        "uninstall", help="Remove this installation's registrations", show_banner=False
    )
    return parser


def _install(extension_id: str, browsers: list[str]) -> int:
    failed = 0
    for browser in browsers:
        try:
            path = install_host(extension_id, browser)
        except OSError as exc:
            print_status_line("error", f"Could not register the bridge with {browser}: {exc}")
            failed = 1
        else:
            print_status_line("ok", f"Bridge registered with {browser} → {path}")
    if not failed:
        print_status_line("info", "Open the extension's settings and press Test bridge.")
    return failed


def _uninstall() -> int:
    failed = 0
    for browser in BROWSERS:
        try:
            if uninstall_host(browser):
                print_status_line("ok", f"Bridge removed from {browser}")
        except OSError as exc:
            print_status_line("error", f"Could not remove the bridge from {browser}: {exc}")
            failed = 1
    return failed


def run(argv: list[str]) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "uninstall":
        return _uninstall()
    if args.detected:
        if args.browser:
            parser.error("--detected already covers every browser; drop the browser name")
        # With no browser yet, registering Chrome lets one installed later work.
        return _install(args.extension_id, detected_browsers() or ["chrome"])
    return _install(args.extension_id, [args.browser or "chrome"])
