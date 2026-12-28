import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

INSTALLER = Path(__file__).resolve().parent.parent / "packaging" / "installer"


@pytest.fixture(scope="module")
def build_bundle():
    spec = importlib.util.spec_from_file_location("build_bundle", INSTALLER / "build_bundle.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_verify_sha256_rejects_a_changed_download(build_bundle, tmp_path):
    archive = tmp_path / "python.tar.gz"
    archive.write_bytes(b"genuine")
    digest = hashlib.sha256(b"genuine").hexdigest()
    build_bundle.verify_sha256(archive, digest)
    archive.write_bytes(b"tampered")
    with pytest.raises(ValueError, match="python.tar.gz"):
        build_bundle.verify_sha256(archive, digest)


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX launcher")
@pytest.mark.parametrize("folder", ["plain", "Zoë & co"])
def test_mac_launcher_runs_the_python_beside_it(build_bundle, tmp_path, folder):
    import subprocess

    out = tmp_path / folder
    fake = out / "python/bin/python3"
    fake.parent.mkdir(parents=True)
    fake.write_text('#!/bin/sh\nprintf "%s\\n" "$DOXXX_BRIDGE" "$@"\n')
    fake.chmod(0o755)
    launcher = build_bundle.write_launcher(out, "mac-arm64")
    assert launcher == out / "doxxx-bridge"
    assert str(tmp_path) not in launcher.read_text()
    shown = subprocess.run([launcher, "a b", "--c"], capture_output=True, text=True, check=True)
    assert shown.stdout.split("\n")[-3:-1] == ["a b", "--c"]
    assert "doxxx.bridge.native_host" in shown.stdout
    assert shown.stdout.split("\n")[0] == str(launcher)


def test_windows_launcher_is_relative_with_crlf(build_bundle, tmp_path):
    launcher = build_bundle.write_launcher(tmp_path, "windows-x64")
    data = launcher.read_bytes()
    assert launcher.name == "doxxx-bridge.cmd"
    lines = data.split(b"\r\n")
    assert lines[:2] == [b"@echo off", b'set "DOXXX_BRIDGE=%~f0"']
    assert lines[2].startswith(b'"%~dp0python\\python.exe" -I ') and lines[2].endswith(b" %*")
    assert b"\n" not in b"".join(lines)


def test_every_target_is_pinned():
    pins = json.loads((INSTALLER / "python.json").read_text())
    assert set(pins["targets"]) == {"mac-arm64", "mac-x64", "windows-x64"}
    for target in pins["targets"].values():
        assert target["url"].startswith("https://github.com/astral-sh/python-build-standalone/")
        assert re.fullmatch(r"[0-9a-f]{64}", target["sha256"])


@pytest.mark.skipif(sys.platform != "darwin", reason="macOS package script")
@pytest.mark.parametrize("home", ["plain", "Zoë & co"])
def test_mac_upgrade_stops_only_the_engine_it_replaces(tmp_path, home):
    import subprocess

    def start(folder):
        program = folder / "python/bin/python3"
        program.parent.mkdir(parents=True)
        program.symlink_to("/bin/sleep")  # macOS kills copies of its own programs
        return subprocess.Popen([program, "30"])

    engine = tmp_path / home / "Library/Application Support/doxxx"
    old, other = start(engine), start(tmp_path / "homebrew")
    try:
        subprocess.run(
            [INSTALLER / "macos/scripts/preinstall", "pkg", tmp_path / home, "/", "/"],
            check=True, env={"PATH": "/usr/bin:/bin"},
        )
        assert old.wait(timeout=5) == -15
        assert other.poll() is None
        assert not (engine / "python").exists()
    finally:
        old.kill()
        other.kill()


def test_workflow_reads_the_version_when_python_prints_crlf(tmp_path):
    """Git Bash keeps the carriage return that Python prints on Windows."""
    import subprocess
    import textwrap

    workflow = (INSTALLER.parent.parent / ".github/workflows/installers.yml").read_text()
    step = workflow.split("- name: Read the version\n")[1].split("- name:")[0]
    script = textwrap.dedent(step.split("run: |\n")[1])
    uv = tmp_path / "uv"
    uv.write_text("#!/bin/sh\nprintf '1.9.0.0\\r\\n'\n")
    uv.chmod(0o755)
    env_file = tmp_path / "env"
    subprocess.run(
        ["bash", "-e", "-c", script], check=True,
        env={"PATH": f"{tmp_path}:/usr/bin:/bin", "SIGNED": "true", "TAG": "v1.9.0.0",
             "GITHUB_ENV": str(env_file)},
    )
    assert env_file.read_bytes() == b"VERSION=1.9.0.0\n"


@pytest.mark.skipif(sys.platform != "darwin", reason="macOS uninstaller")
@pytest.mark.parametrize("damage", ["engine crashes", "python is gone"])
def test_mac_uninstaller_removes_a_damaged_engine(tmp_path, damage):
    import shutil
    import subprocess

    engine = tmp_path / "Library/Application Support/doxxx"
    engine.mkdir(parents=True)
    launcher = engine / "doxxx-bridge"
    launcher.write_text("#!/bin/sh\nexit 1\n")
    launcher.chmod(0o755)
    if damage == "engine crashes":
        (engine / "python/bin").mkdir(parents=True)
    hosts = tmp_path / "Library/Application Support/Google/Chrome/NativeMessagingHosts"
    hosts.mkdir(parents=True)
    uninstaller = tmp_path / "Uninstall doxxx.command"
    shutil.copy(INSTALLER / "macos/Uninstall doxxx.command", uninstaller)

    done = subprocess.run(
        [uninstaller], env={"PATH": "/usr/bin:/bin", "HOME": str(tmp_path)},
        capture_output=True, text=True,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    assert not engine.exists() and not uninstaller.exists()
    assert "couldn't disconnect" in done.stdout
