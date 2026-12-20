"""Chrome native messaging framing.

Chrome talks to a native host over stdin/stdout with a 4-byte length prefix
(native byte order) followed by a UTF-8 JSON body. Anything the host writes
to stdout must be a framed message, so all human output goes to stderr.
"""

from __future__ import annotations

import json
import struct
from typing import Any, BinaryIO

# Chrome rejects host -> browser messages larger than 1 MB.
MAX_OUTGOING = 1_000_000


def read_message(stream: BinaryIO) -> dict[str, Any] | None:
    """Read one framed JSON message, or None on EOF/short read."""
    header = stream.read(4)
    if len(header) < 4:
        return None
    (length,) = struct.unpack("=I", header)
    body = stream.read(length)
    if len(body) < length:
        return None
    return json.loads(body.decode("utf-8"))


def encode_message(payload: dict[str, Any]) -> bytes:
    # Scraped bios can end in half an emoji (a lone surrogate), which strict
    # UTF-8 refuses to encode; one bad character must not abort the sweep.
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode(
        "utf-8", "replace"
    )
    return struct.pack("=I", len(data)) + data


def write_message(stream: BinaryIO, payload: dict[str, Any]) -> None:
    stream.write(encode_message(payload))
    stream.flush()
