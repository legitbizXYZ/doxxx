"""Native messaging host for the doxxx Chrome extension.

Chrome launches this executable (installed as ``doxxx-bridge``) when the
extension calls ``chrome.runtime.connectNative("com.doxxx.bridge")`` and
speaks framed JSON over stdin/stdout. ``doxxx-bridge install <extension-id>``
registers it with the browser.
"""

from __future__ import annotations

import sys
from typing import Any

from doxxx.bridge.protocol import read_message, write_message
from doxxx.bridge.scanner import scan
from doxxx.core.version import load_local_version

# stdout carries the protocol; keep a handle to the real stream because main()
# points sys.stdout at stderr.
_OUT = sys.stdout.buffer


def _emit(payload: dict[str, Any]) -> None:
    write_message(_OUT, payload)


def _handle(request: dict[str, Any]) -> None:
    action = request.get("action") or "scan"
    if action == "ping":
        version, version_type = load_local_version()
        _emit(
            {
                "id": request.get("id"),
                "type": "pong",
                "version": version,
                "version_type": version_type,
                "python": sys.version.split()[0],
            }
        )
        return

    if action != "scan":
        raise ValueError(f"Unknown action '{action}'. Use scan or ping.")

    scan(request, _emit)


def main() -> None:
    """Serve the browser, or run the installer when a person is at the keyboard.

    Chrome passes the extension's origin as the first argument and always
    connects stdin to a pipe.
    """
    if sys.argv[1:2] and sys.argv[1] in ("install", "-h", "--help") or sys.stdin.isatty():
        from doxxx.bridge.install import run

        sys.exit(run(sys.argv[1:]))
    serve()


def serve() -> None:
    """Read requests until Chrome closes the pipe, one framed reply at a time."""
    # For the whole process, not per category: a module thread that outlives its
    # timeout can still print after the scan moved on, and one stray byte on the
    # real stdout breaks the framing.
    sys.stdout = sys.stderr
    while True:
        try:
            request = read_message(sys.stdin.buffer)
        except Exception as exc:  # malformed framing ends the conversation
            print(f"doxxx-bridge: could not read request: {exc}", file=sys.stderr)
            return
        if request is None:
            return

        try:
            if not isinstance(request, dict):
                raise ValueError("Malformed request: expected a JSON object.")
            _handle(request)
        except Exception as exc:
            _emit(
                {
                    "id": request.get("id") if isinstance(request, dict) else None,
                    "type": "error",
                    "message": str(exc) or type(exc).__name__,
                }
            )


if __name__ == "__main__":
    main()
