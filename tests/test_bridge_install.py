import io
import json
import os
import sys
import types
from pathlib import Path

import pytest

from doxxx.bridge import install

EXTENSION_ID = "abcdefghijklmnopabcdefghijklmnop"


@pytest.fixture
def home(monkeypatch, tmp_path):
    bridge = tmp_path / "bin" / "doxxx-bridge"
    bridge.parent.mkdir()
    bridge.write_text("#!/bin/sh\n")
    bridge.chmod(0o755)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("DOXXX_BRIDGE", str(bridge))
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    return tmp_path


@pytest.mark.parametrize(
    "platform, browser, expected",
    [
        ("darwin", "chrome", "Library/Application Support/Google/Chrome/NativeMessagingHosts"),
        ("darwin", "edge", "Library/Application Support/Microsoft Edge/NativeMessagingHosts"),
        ("linux", "chrome", ".config/google-chrome/NativeMessagingHosts"),
        ("linux", "brave", ".config/BraveSoftware/Brave-Browser/NativeMessagingHosts"),
    ],
)
def test_install_writes_the_manifest(monkeypatch, home, platform, browser, expected):
    monkeypatch.setattr(sys, "platform", platform)
    assert install.run(["install", EXTENSION_ID, browser]) == 0
    manifest = json.loads((home / expected / "com.doxxx.bridge.json").read_text())
    assert manifest["name"] == "com.doxxx.bridge"
    assert manifest["path"] == str(home / "bin" / "doxxx-bridge")
    assert manifest["type"] == "stdio"
    assert manifest["allowed_origins"] == [f"chrome-extension://{EXTENSION_ID}/"]


def test_linux_honours_xdg_config_home(monkeypatch, home):
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(home / "xdg"))
    path = install.install_host(EXTENSION_ID, "chromium")
    assert path.parent == home / "xdg/chromium/NativeMessagingHosts"


@pytest.fixture
def registry(monkeypatch, home):
    """Windows with an in-memory registry: {(root, path): default value}."""
    keys: dict = {}

    class _Key:
        def __init__(self, ident):
            self.ident = ident

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    def open_key(root, path):
        if (root, path) not in keys:
            raise FileNotFoundError(path)
        return _Key((root, path))

    def create_key(root, path):
        keys.setdefault((root, path), None)
        return _Key((root, path))

    def delete_key(root, path):
        open_key(root, path)
        del keys[(root, path)]

    winreg = types.ModuleType("winreg")
    winreg.HKEY_CURRENT_USER = "HKCU"  # type: ignore[attr-defined]
    winreg.HKEY_LOCAL_MACHINE = "HKLM"  # type: ignore[attr-defined]
    winreg.REG_SZ = 1  # type: ignore[attr-defined]
    winreg.CreateKey = create_key  # type: ignore[attr-defined]
    winreg.OpenKey = open_key  # type: ignore[attr-defined]
    winreg.DeleteKey = delete_key  # type: ignore[attr-defined]
    winreg.QueryValueEx = lambda key, name: (keys[key.ident], 1)  # type: ignore[attr-defined]
    winreg.SetValueEx = (  # type: ignore[attr-defined]
        lambda key, name, reserved, kind, value: keys.update({key.ident: value})
    )
    monkeypatch.setitem(sys.modules, "winreg", winreg)
    monkeypatch.setattr(install, "bridge_executable", lambda: r"C:\doxxx\doxxx-bridge.exe")
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setenv("LOCALAPPDATA", str(home / "local"))
    return keys


EDGE_KEY = ("HKCU", r"Software\Microsoft\Edge\NativeMessagingHosts\com.doxxx.bridge")


def test_windows_registers_the_manifest(registry):
    path = install.install_host(EXTENSION_ID, "edge")

    assert json.loads(path.read_text())["path"] == r"C:\doxxx\doxxx-bridge.exe"
    assert registry == {EDGE_KEY: str(path)}


def test_windows_uninstall_removes_key_and_manifest(registry):
    path = install.install_host(browser="edge")
    assert install.uninstall_host("edge") is True
    assert registry == {} and not path.exists()


def test_windows_uninstall_keeps_a_key_that_points_elsewhere(registry, home):
    path = install.install_host(browser="edge")
    other = home / "other.json"
    other.write_text(json.dumps({"path": r"C:\scoop\doxxx-bridge.exe"}))
    registry[EDGE_KEY] = str(other)
    assert install.uninstall_host("edge") is False
    assert registry == {EDGE_KEY: str(other)} and other.exists() and path.exists()


@pytest.mark.parametrize("root", ["HKCU", "HKLM"])
def test_windows_detects_browsers_by_folder_or_key(registry, home, root):
    (home / "local/Google/Chrome/User Data").mkdir(parents=True)
    registry[(root, r"Software\Vivaldi")] = None
    assert install.detected_browsers() == ["chrome", "vivaldi"]


def test_bad_extension_id_is_a_usage_error(home):
    with pytest.raises(SystemExit) as exc:
        install.run(["install", "not-an-id"])
    assert exc.value.code == 2
    assert not (home / "Library").exists() and not (home / ".config").exists()


def test_broken_override_is_reported(monkeypatch, home, capsys):
    monkeypatch.setenv("DOXXX_BRIDGE", str(home / "missing"))
    assert install.run(["install", EXTENSION_ID]) == 1
    assert "DOXXX_BRIDGE" in capsys.readouterr().out


def test_executable_keeps_package_manager_symlinks(monkeypatch, home):
    link = home / "doxxx-bridge"
    link.symlink_to(home / "bin" / "doxxx-bridge")
    monkeypatch.delenv("DOXXX_BRIDGE")
    monkeypatch.setattr(sys, "argv", [str(link), "install", EXTENSION_ID])
    assert install.bridge_executable() == os.path.abspath(link)
    assert Path(install.bridge_executable()).is_symlink()


PUBLISHED = "kjicfaknpcanlhbifmogmcoaocipeggk"
SUPPORT = "Library/Application Support"
HOSTS = "NativeMessagingHosts/com.doxxx.bridge.json"


@pytest.fixture
def mac(monkeypatch, home):
    monkeypatch.setattr(sys, "platform", "darwin")
    return home / SUPPORT


def test_install_defaults_to_the_published_extension(mac):
    assert install.run(["install"]) == 0
    manifest = json.loads((mac / "Google/Chrome" / HOSTS).read_text())
    assert manifest["allowed_origins"] == [f"chrome-extension://{PUBLISHED}/"]


def test_detected_registers_only_present_browsers(mac):
    for name in ("BraveSoftware/Brave-Browser", "Microsoft Edge"):
        (mac / name).mkdir(parents=True)
    assert install.detected_browsers() == ["brave", "edge"]
    assert install.run(["install", "--detected"]) == 0
    assert (mac / "BraveSoftware/Brave-Browser" / HOSTS).exists()
    assert (mac / "Microsoft Edge" / HOSTS).exists()
    assert not (mac / "Google").exists()


def test_detected_falls_back_to_chrome(mac):
    assert install.detected_browsers() == []
    assert install.run(["install", "--detected"]) == 0
    assert (mac / "Google/Chrome" / HOSTS).exists()


def test_detected_with_a_browser_is_a_usage_error(mac):
    with pytest.raises(SystemExit) as exc:
        install.run(["install", EXTENSION_ID, "brave", "--detected"])
    assert exc.value.code == 2
    assert not mac.exists()


def test_detected_tries_every_browser_before_failing(mac):
    (mac / "Google/Chrome").mkdir(parents=True)
    (mac / "Google/Chrome/NativeMessagingHosts").write_text("in the way")
    (mac / "Microsoft Edge").mkdir()
    assert install.run(["install", "--detected"]) == 1
    assert (mac / "Microsoft Edge" / HOSTS).exists()


def test_uninstall_leaves_other_installations_alone(mac):
    ours, theirs = install.install_host(browser="chrome"), install.install_host(browser="brave")
    data = json.loads(theirs.read_text())
    theirs.write_text(json.dumps({**data, "path": "/opt/homebrew/bin/doxxx-bridge"}))
    assert install.run(["uninstall"]) == 0
    assert not ours.exists() and theirs.exists()


def test_uninstall_with_nothing_registered(mac):
    assert install.run(["uninstall"]) == 0


def test_uninstall_keeps_an_unreadable_manifest(mac):
    path = install.install_host()
    path.write_text("{not json")
    assert install.run(["uninstall"]) == 0
    assert path.exists()


def test_main_treats_uninstall_as_a_command_without_a_terminal(monkeypatch):
    from doxxx.bridge import native_host

    calls = []
    monkeypatch.setattr(sys, "argv", ["doxxx-bridge", "uninstall"])
    monkeypatch.setattr(sys, "stdin", io.StringIO(""))
    monkeypatch.setattr(install, "run", lambda argv: calls.append(argv) or 0)
    monkeypatch.setattr(native_host, "serve", lambda: calls.append("served"))
    with pytest.raises(SystemExit):
        native_host.main()
    assert calls == [["uninstall"]]
