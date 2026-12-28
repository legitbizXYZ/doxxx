"""Prove that a built or installed engine works, the way a browser would use it.

    python smoke.py "~/Library/Application Support/doxxx/doxxx-bridge" --version 1.9.0.0
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ORIGIN = "chrome-extension://kjicfaknpcanlhbifmogmcoaocipeggk/"
WINDOWS = sys.platform == "win32"

_COUNT_MODULES = """
from doxxx.cli.banner import count_modules
from doxxx.core.helpers import load_categories, load_modules, load_phone_categories
kinds = (load_categories(is_email=False), load_categories(is_email=True), load_phone_categories())
loaded = sum(len(load_modules(path)) for kind in kinds for path in kind.values())
print(loaded, count_modules()[0])
"""


def bare_environment() -> dict[str, str]:
    """Only system folders on PATH, so a Python on this machine can't help."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("PYTHON", "VIRTUAL_ENV"))}
    root = os.environ.get("SYSTEMROOT", r"C:\Windows")
    env["PATH"] = rf"{root}\System32;{root}" if WINDOWS else "/usr/bin:/bin"
    return env


def ping(launcher: Path) -> dict:
    if WINDOWS:
        # Chrome starts batch files through cmd.exe with this quoting.
        command: str | list[str] = f'cmd.exe /d /s /c ""{launcher}" {ORIGIN} --parent-window=0"'
    else:
        command = [str(launcher), ORIGIN]
    # The id holds the bytes a text-mode pipe would change.
    request = {"id": "a\n\r\n\x1a\u00eb", "action": "ping"}
    body = json.dumps(request, ensure_ascii=False).encode()
    done = subprocess.run(
        command, input=struct.pack("=I", len(body)) + body, capture_output=True,
        env=bare_environment(), timeout=60,
    )
    if len(done.stdout) < 4:
        raise SystemExit(f"no reply from {launcher}: {done.stderr.decode(errors='replace')}")
    size = struct.unpack("=I", done.stdout[:4])[0]
    if size != len(done.stdout) - 4:
        raise SystemExit(f"broken framing: header says {size}, got {len(done.stdout) - 4} bytes")
    reply = json.loads(done.stdout[4:])
    if reply.get("type") != "pong" or reply.get("id") != request["id"]:
        raise SystemExit(f"unexpected reply: {reply}")
    return reply


def check_version(launcher: Path, version: str) -> None:
    found = ping(launcher)["version"]
    if found != version:
        raise SystemExit(f"engine reports {found}, expected {version}")


def check_modules(launcher: Path) -> int:
    python = launcher.parent / ("python/python.exe" if WINDOWS else "python/bin/python3")
    done = subprocess.run(
        [str(python), "-I", "-c", _COUNT_MODULES], capture_output=True, text=True,
        env=bare_environment(), timeout=300,
    )
    if done.returncode:
        raise SystemExit(f"modules failed to load:\n{done.stderr[-2000:]}")
    loaded, expected = map(int, done.stdout.split()[-2:])
    if not loaded or loaded != expected:
        raise SystemExit(f"loaded {loaded} of {expected} modules")
    return loaded


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("launcher", type=Path)
    parser.add_argument("--version", required=True)
    args = parser.parse_args()
    launcher = args.launcher.expanduser().absolute()

    check_version(launcher, args.version)
    print(f"ok: pong from {launcher}")
    print(f"ok: {check_modules(launcher)} modules load")
    with tempfile.TemporaryDirectory() as temp:
        moved = Path(temp) / "Zo\u00eb & co" / "doxxx"
        shutil.copytree(launcher.parent, moved, symlinks=True)
        check_version(moved / launcher.name, args.version)
    print("ok: runs from a folder with spaces, accents and &")


if __name__ == "__main__":
    main()
