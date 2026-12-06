#!/usr/bin/env python3
"""Hand-in program for the make.fun Cutest Cat Photo Contest entry.

Copies the shipped entry.png (drawn by make_image.py) to the output
directory as entry.png, then verifies it against the contest gate:
a whole PNG, 1024x1024 pixels, at most 1 MiB. Standard library only.
Deterministic: the same input file always produces the same output.
"""
import hashlib
import os
import shutil
import struct
import sys

MAX_BYTES = 1_048_576
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "entry.png")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, "entry.png")

    with open(src, "rb") as f:
        data = f.read()

    if not data.startswith(PNG_MAGIC):
        print("FAIL: entry.png is not a PNG", file=sys.stderr)
        return 1
    if len(data) > MAX_BYTES:
        print(f"FAIL: entry.png is {len(data)} bytes, over the 1 MiB gate", file=sys.stderr)
        return 1
    # IHDR is the first chunk: width and height are big-endian uint32
    # at byte offsets 16 and 20.
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != (1024, 1024):
        print(f"FAIL: entry.png is {width}x{height}, gate wants 1024x1024", file=sys.stderr)
        return 1
    # A whole PNG ends with the IEND chunk.
    if b"IEND" not in data[-16:]:
        print("FAIL: entry.png looks truncated (no IEND)", file=sys.stderr)
        return 1

    shutil.copyfile(src, dst)
    digest = hashlib.sha256(data).hexdigest()
    print(f"entry.png -> {dst}")
    print(f"size: {len(data)} bytes, dimensions: {width}x{height}")
    print(f"sha256: {digest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
