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


def test_windows_registers_the_manifest(monkeypatch, home):
    values = {}

    class _Key:
        def __init__(self, path):
            self.path = path

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    winreg = types.ModuleType("winreg")
    winreg.HKEY_CURRENT_USER = "HKCU"  # type: ignore[attr-defined]
    winreg.REG_SZ = 1  # type: ignore[attr-defined]
    winreg.CreateKey = lambda root, path: _Key(path)  # type: ignore[attr-defined]
    winreg.SetValueEx = (  # type: ignore[attr-defined]
        lambda key, name, reserved, kind, value: values.update({key.path: (name, value)})
    )
    monkeypatch.setitem(sys.modules, "winreg", winreg)
    monkeypatch.setattr(install, "bridge_executable", lambda: r"C:\doxxx\doxxx-bridge.exe")
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setenv("LOCALAPPDATA", str(home / "local"))

    path = install.install_host(EXTENSION_ID, "edge")

    assert json.loads(path.read_text())["path"] == r"C:\doxxx\doxxx-bridge.exe"
    key = r"Software\Microsoft\Edge\NativeMessagingHosts\com.doxxx.bridge"
    assert values == {key: ("", str(path))}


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
