"""Build the folder the installers ship: a private CPython with doxxx inside.

    python build_bundle.py --target mac-arm64 --wheel dist/doxxx-*.whl --out build/bundle

Runs on the machine it builds for, because the last step compiles bytecode with
the bundled Python. Needs ``uv`` on PATH.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import shutil
import subprocess
import sys
import tarfile
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
TARGETS = {
    "mac-arm64": ("darwin", "arm64"),
    "mac-x64": ("darwin", "x86_64"),
    "windows-x64": ("win32", "amd64"),
}

# Launchers name themselves in DOXXX_BRIDGE, so `install` registers the launcher.
# -I keeps the user's PYTHON* variables and site-packages out. UTF-8 mode is for
# Windows, where a redirected stdout uses a code page without the bridge's arrows.
_RUN = "-I -X utf8 -m doxxx.bridge.native_host"
_POSIX_LAUNCHER = f"""#!/bin/sh
here=$(cd "$(dirname "$0")" && pwd)
DOXXX_BRIDGE="$here/doxxx-bridge" exec "$here/python/bin/python3" {_RUN} "$@"
"""
_WINDOWS_LAUNCHER = (
    '@echo off\r\nset "DOXXX_BRIDGE=%~f0"\r\n' f'"%~dp0python\\python.exe" {_RUN} %*\r\n'
)

# Parts of CPython the engine never uses. Every native file left in has to be signed.
_UNUSED = (
    "ensurepip", "idlelib", "tkinter", "turtledemo", "test",
    "site-packages/pip", "site-packages/pip-*",
    "lib-dynload/_tkinter*",
)


def verify_sha256(path: Path, expected: str) -> None:
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected:
        raise ValueError(f"{path.name}: expected SHA-256 {expected}, got {actual}")


def write_launcher(out: Path, target: str) -> Path:
    """Write the script the browser starts; it finds Python relative to itself."""
    windows = target.startswith("windows")
    launcher = out / ("doxxx-bridge.cmd" if windows else "doxxx-bridge")
    launcher.write_bytes((_WINDOWS_LAUNCHER if windows else _POSIX_LAUNCHER).encode())
    launcher.chmod(0o755)
    return launcher


def bundled_python(out: Path) -> Path:
    windows = out / "python/python.exe"
    return windows if windows.exists() else out / "python/bin/python3"


def _fetch_python(target: str, cache: Path) -> Path:
    pin = json.loads((HERE / "python.json").read_text())["targets"][target]
    cache.mkdir(parents=True, exist_ok=True)
    archive = cache / urllib.parse.unquote(pin["url"].rsplit("/", 1)[1])
    if not archive.exists():
        partial = archive.with_suffix(".part")
        with urllib.request.urlopen(pin["url"], timeout=60) as response, partial.open("wb") as file:
            shutil.copyfileobj(response, file)
        partial.replace(archive)
    verify_sha256(archive, pin["sha256"])
    return archive


def _trim(python: Path) -> None:
    windows = (python / "python.exe").exists()
    stdlib = python / "Lib" if windows else next((python / "lib").glob("python3.*"))
    doomed = [path for pattern in _UNUSED for path in stdlib.glob(pattern)]
    if windows:
        doomed += [python / "tcl", *python.glob("DLLs/_tkinter*"), *python.glob("DLLs/t*86t.dll")]
    else:
        # tcl8.6, tk8.6, itcl..., thread...: script folders beside the standard library
        doomed += [p for p in (python / "lib").glob("*") if p.name.startswith(("tcl", "tk", "itcl", "thread", "libtcl", "libtk"))]
    for path in doomed:
        if path.is_dir():
            shutil.rmtree(path)
        elif path.exists():
            path.unlink()


def _drop_scripts(python: Path) -> None:
    """Command wrappers hard-code the build machine's path and would not run."""
    shutil.rmtree(python / "Scripts", ignore_errors=True)
    for path in (python / "bin").glob("*"):
        if not path.name.startswith("python") or path.name.endswith("config"):
            path.unlink()
    shutil.rmtree(python / "include", ignore_errors=True)
    shutil.rmtree(python / "share", ignore_errors=True)


def build(target: str, wheel: Path, out: Path, cache: Path) -> Path:
    system, machine = TARGETS[target]
    if (sys.platform, platform.machine().lower()) != (system, machine):
        raise SystemExit(f"{target} has to be built on {system}/{machine}")
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"{out} is not empty")
    out.mkdir(parents=True, exist_ok=True)

    with tarfile.open(_fetch_python(target, cache)) as archive:
        archive.extractall(out, filter="data")
    _trim(out / "python")

    python = bundled_python(out)
    # Copies, never links: signing edits these files, and uv's cache must not change.
    install = [
        "uv", "pip", "install", "--python", str(python), "--break-system-packages",
        "--link-mode", "copy", "--only-binary", ":all:",
    ]
    subprocess.run(
        [*install, "--require-hashes", "-r", str(HERE / "requirements.lock")], check=True
    )
    subprocess.run([*install, "--no-deps", str(wheel)], check=True)

    _drop_scripts(out / "python")

    # Unchecked bytecode stays valid when an installer changes file times. Without
    # it, the first scan compiles thousands of modules.
    subprocess.run(
        [
            str(python), "-I", "-m", "compileall", "-q", "-f", "-j", "0",
            "--invalidation-mode", "unchecked-hash", "-s", str(out), str(out / "python"),
        ],
        check=True,
    )
    return write_launcher(out, target)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--target", required=True, choices=list(TARGETS))
    parser.add_argument("--wheel", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--cache", type=Path, default=HERE / "build" / "cache")
    args = parser.parse_args()
    print(build(args.target, args.wheel.resolve(), args.out.resolve(), args.cache.resolve()))


if __name__ == "__main__":
    main()
