"""Stronger blue for Tabasa's eyes: palette colour 8 on top of rebuild_t122.py."""

import argparse
import hashlib
import struct
from pathlib import Path

from pose_colours import specs

COUNT = 18  # hook banks and the bank of the small fighters
COLOURS = {8: "45d"}


def build(rom: bytes) -> bytes:
    before = specs()["TABASA"]["palette"]
    after = [COLOURS.get(i, c) for i, c in enumerate(before)]
    # Colour 0 differs between the copies.
    old, new = (
        struct.pack("<15H", *(int(c, 16) for c in p[1:])) for p in (before, after)
    )
    if rom.count(old) != COUNT:
        raise ValueError("palette not found")
    rom = rom.replace(old, new)
    return rom[:-2] + struct.pack("<H", sum(rom[:-2]) & 0xFFFF)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("rom", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    data = build(a.rom.read_bytes())
    a.output.write_bytes(data)
    print(hashlib.sha256(data).hexdigest())
