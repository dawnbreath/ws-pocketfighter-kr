"""Repaint the twelve portraits for T119 to T121 (data/palettes/t119.json).

The dark square in the "VS" letters of the versus screen goes, too.

Input is T117. Of the portraits only tiles and palettes in bank 09 change: the bank
is built twice, with the colours of T108 and with the new ones, and the bytes that
differ are replaced after checking that the ROM still holds the old ones.
"""

import argparse
import hashlib
import json
from pathlib import Path
import struct

from asm import assemble
from portrait_colours import DATA, FIGHTERS, portrait
from rebuild_t108 import BANK, portrait_bank

NEW = DATA.with_name("t119.json")


def banks(folder: Path) -> list[bytes]:
    dumps = {
        n: [(folder / f"{screen}_{n}.bin").read_bytes() for screen in ("select", "versus")]
        for n in FIGHTERS
    }
    out = []
    for path in (DATA, NEW):
        specs = json.loads(path.read_text())["portraits"]
        found = [portrait(*dumps[n], specs[n]) for n in FIGHTERS]
        if path == DATA:  # T108 did not look at the cut
            for f in found:
                del f["crop_second"]
        out.append(portrait_bank(found, {"SHORT_ROWS": 1}))
    return out


def versus(result: bytearray) -> None:
    """Keep the empty tile of the "VS" letters transparent (versus_blank.asm)."""
    base = BANK << 16
    bank = bytes(result[base : base + 0x10000])
    test = bytes.fromhex("80bf00800174")  # cmp byte [bx+FLAGS],1 / je .opaque
    if bank.count(test) != 1:
        raise ValueError("unexpected conversion loop")
    at = bank.index(test)
    defines = {"PLAIN": at + 7, "OPAQUE": at + 7 + bank[at + 6]}
    free = len(bank.rstrip(b"\xff")) + 16
    code = assemble("versus_blank", {**defines, "AT": free})[0]
    if free + len(code) > len(bank):
        raise ValueError("bank 09 is full")
    result[base + free : base + free + len(code)] = code
    jump = struct.pack("<BH", 0xE9, free - at - 3 & 65535)
    result[base + at : base + at + 7] = jump + bytes([0x90] * 4)
    print(f"bank 09: {free + len(code):04x} used")


def build(rom: bytes, old: bytes, new: bytes) -> bytes:
    if len(old) != len(new):
        raise ValueError("bank layout changed")
    result = bytearray(rom)
    changed = 0
    for i, (a, b) in enumerate(zip(old, new)):
        if a != b:
            if rom[BANK << 16 | i] != a:
                raise ValueError(f"bank 09 differs from T108 at {i:04x}")
            result[BANK << 16 | i] = b
            changed += 1
    print(changed, "bytes changed")
    versus(result)
    struct.pack_into("<H", result, len(result) - 2, sum(result[:-2]) & 65535)
    return bytes(result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("t117", type=Path)
    p.add_argument("dumps", type=Path, help="private RAM dumps of portrait_colours.py")
    p.add_argument("output", type=Path)
    a = p.parse_args()
    a.output.write_bytes(build(a.t117.read_bytes(), *banks(a.dumps)))
    print(hashlib.sha256(a.output.read_bytes()).hexdigest())
