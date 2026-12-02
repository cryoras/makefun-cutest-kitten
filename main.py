"""Copy the bundled kitten JPEG to the make.fun output path and check its gate.

The image is copied byte for byte as ``entry.png`` (the harness accepts JPEG
content regardless of the output filename). Before copying, this entrypoint
checks the file size, JPEG signature, and dimensions without third-party
libraries. Any failed check is reported to standard error and exits nonzero.
"""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import sys


MAX_BYTES = 1_048_576
EXPECTED_DIMENSIONS = (1024, 1024)
SOF_MARKERS = {
    0xC0, 0xC1, 0xC2, 0xC3,
    0xC5, 0xC6, 0xC7,
    0xC9, 0xCA, 0xCB,
    0xCD, 0xCE, 0xCF,
}


def jpeg_dimensions(data: bytes) -> tuple[int, int]:
    """Return (width, height) from a JPEG start-of-frame marker."""
    if not data.startswith(b"\xff\xd8"):
        raise ValueError("missing JPEG start-of-image marker")

    position = 2
    while position < len(data):
        if data[position] != 0xFF:
            raise ValueError("invalid JPEG marker sequence")
        while position < len(data) and data[position] == 0xFF:
            position += 1
        if position >= len(data):
            break

        marker = data[position]
        position += 1
        if marker == 0x00:
            raise ValueError("unexpected byte stuffing before image data")
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7 or marker == 0x01:
            if marker == 0xD9:
                break
            continue
        if position + 2 > len(data):
            break

        segment_length = int.from_bytes(data[position:position + 2], "big")
        if segment_length < 2:
            raise ValueError("invalid JPEG segment length")
        segment_start = position + 2
        segment_end = position + segment_length
        if segment_end > len(data):
            raise ValueError("truncated JPEG segment")

        if marker in SOF_MARKERS:
            if segment_length < 7:
                raise ValueError("truncated JPEG start-of-frame segment")
            height = int.from_bytes(data[segment_start + 1:segment_start + 3], "big")
            width = int.from_bytes(data[segment_start + 3:segment_start + 5], "big")
            return width, height
        if marker == 0xDA:
            break
        position = segment_end

    raise ValueError("JPEG has no readable start-of-frame dimensions")


def main() -> int:
    source = Path(__file__).resolve().with_name("entry.jpg")
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    destination = output_dir / "entry.png"

    try:
        data = source.read_bytes()
        if not data:
            raise ValueError("image file is empty")
        if len(data) > MAX_BYTES:
            raise ValueError(f"image is {len(data)} bytes; maximum is {MAX_BYTES}")
        if not data.startswith(b"\xff\xd8\xff"):
            raise ValueError("image does not have the JPEG FF D8 FF signature")
        dimensions = jpeg_dimensions(data)
        if dimensions != EXPECTED_DIMENSIONS:
            raise ValueError(
                f"image dimensions are {dimensions[0]}x{dimensions[1]}; "
                f"expected {EXPECTED_DIMENSIONS[0]}x{EXPECTED_DIMENSIONS[1]}"
            )

        output_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
    except (OSError, ValueError) as error:
        print(f"entry image check failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
