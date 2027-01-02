"""Unused palette colours of small fighters, on top of rebuild_t122.py.

Tabasa: blue for eyes and cat, yellow for the staff. Ken: white teeth of the horse, blue
jeans. Zangief: blue working trousers, grey stone and steel. Gouki: gold for shield and
wood, silver for the sword. Chun-Li: grey for guns and smoke. Ibuki: green kimono, white
face, red hem.
"""

import argparse
import hashlib
import struct
from pathlib import Path

from pose_colours import specs

COUNT = 18  # hook banks and the bank of the small fighters
COLOURS = {
    "TABASA": {4: "c92", 8: "57c", 13: "4a4"},
    "KEN": {5: "f33", 8: "fff", 12: "48a"},
    "DAN": {8: "fff", 12: "e92"},
    "ZANGIEF": {4: "349", 8: "aaa"},
    "GOUKI": {8: "eb7", 12: "dde"},
    "CHUN-LI": {4: "999"},
    "FELICIA": {13: "fc3"},
    "IBUKI": {8: "436", 11: "a12", 12: "fff"},
}
# Already changed by an earlier build.
BUILT = {"GOUKI": {13: "934", 14: "612", 15: "301"}}


def build(rom: bytes) -> bytes:
    for fighter, colours in COLOURS.items():
        built = BUILT.get(fighter, {})
        before = [built.get(i, c) for i, c in enumerate(specs()[fighter]["palette"])]
        after = [colours.get(i, c) for i, c in enumerate(before)]
        # Colour 0 differs between the copies.
        old, new = (
            struct.pack("<15H", *(int(c, 16) for c in p[1:])) for p in (before, after)
        )
        if rom.count(old) != COUNT:
            raise ValueError(f"palette of {fighter} not found {rom.count(old)}")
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
