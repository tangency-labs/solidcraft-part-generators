"""The library's card picture (library.toml `card`): the picture SolidCraft's 'Find libraries…' panel shows for the
library. tools/release attaches it to the GitHub release as <library>-card-<version>.png and pins it in the parts index
manifest as release.artwork; the index's own CI checks the same limits (tangency-labs/solidcraft-parts docs/manifest.md).
It is our own render of a few of our parts (tools/card), never a vendor picture."""
from __future__ import annotations

import hashlib
from pathlib import Path

MAX_BYTES = 256 * 1024
PX = (64, 1024)
SIGNATURE = b"\x89PNG\r\n\x1a\n"


def png_size(data: bytes) -> tuple[int, int]:
    """(width, height) from a PNG's IHDR chunk; ValueError when the bytes are not a PNG."""
    if len(data) < 24 or data[:8] != SIGNATURE or data[12:16] != b"IHDR":
        raise ValueError("not a PNG file")
    return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")


def check(path: Path) -> dict:
    """{sha256, size, width, height} of a card picture within the parts index's limits; ValueError otherwise."""
    data = path.read_bytes()
    width, height = png_size(data)
    if len(data) > MAX_BYTES:
        raise ValueError(f"{path.name} is {len(data)} bytes; the parts index allows at most {MAX_BYTES}")
    lo, hi = PX
    if not (lo <= width <= hi and lo <= height <= hi):
        raise ValueError(f"{path.name} is {width}x{height} pixels; each side must be {lo} to {hi}")
    return {"sha256": hashlib.sha256(data).hexdigest(), "size": len(data), "width": width, "height": height}
