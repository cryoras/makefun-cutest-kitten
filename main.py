"""Copy the prepared make.fun entry image to the grader output directory.

The entry is one AI-generated picture of a kitten (a grey-white kitten
reaching for an orange butterfly, golden evening light). The picture is
stored in this repository as entry.jpg (JPEG, 1024x1024, under the 1 MiB
gate cap) because a photographic PNG of the same picture is over the cap,
and the bounty gate accepts a whole PNG or JPEG. The harness runs with no
network, so the picture must travel inside the bundle, never be fetched
at runtime. This program only copies the bundled file to /output/entry.png
and checks it against the gate limits.
"""

from pathlib import Path
import os
import shutil
import sys

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "entry.jpg"
OUTPUT = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
DESTINATION = OUTPUT / "entry.png"


def jpeg_dimensions(data):
    """Return the (width, height) of a JPEG from its SOF marker, or None."""
    # Markers: SOI is 0xFFD8, then segments of 0xFF <marker> <len:2> <data>.
    # A Start-of-Frame segment (0xC0-0xCF except 0xC4, 0xC8, 0xCC) holds
    # precision (1 byte), height (2 bytes), width (2 bytes).
    pos = 2
    while pos + 1 < len(data):
        if data[pos] != 0xFF:
            pos += 1
            continue
        marker = data[pos + 1]
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        if pos + 4 > len(data):
            break
        length = int.from_bytes(data[pos + 2:pos + 4], "big")
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            if pos + 9 > len(data):
                break
            height = int.from_bytes(data[pos + 5:pos + 7], "big")
            width = int.from_bytes(data[pos + 7:pos + 9], "big")
            return width, height
        pos += 2 + length
    return None


OUTPUT.mkdir(parents=True, exist_ok=True)
shutil.copyfile(SOURCE, DESTINATION)

# Recheck the bundled JPEG against the sealed image gate and report issues.
data = SOURCE.read_bytes()
problems = []
if len(data) > 1_048_576:
    problems.append(f"picture cap: entry.jpg is {len(data)} bytes (max 1048576)")
if len(data) < 3 or data[:3] != b"\xff\xd8\xff":
    problems.append("picture: entry.jpg is not a readable JPEG")
else:
    dimensions = jpeg_dimensions(data)
    if dimensions is None:
        problems.append("picture: could not read entry.jpg dimensions")
    elif dimensions != (1024, 1024):
        problems.append(
            f"picture cap: entry.jpg is {dimensions[0]}x{dimensions[1]} "
            "pixels (expected 1024x1024)"
        )
if problems:
    print(
        f"main.py: copied entry.jpg, but the gate check found "
        f"({len(problems)} reason{'s' if len(problems) != 1 else ''}):",
        file=sys.stderr,
    )
    for problem in problems:
        print(f"  {problem}", file=sys.stderr)
