"""Fighter tiles that are ready before their sprites are shown.

Input is T110. Adds src/ready_tiles.asm to every image of the colour bank and
enters it from the sprite hook and from the copier hook. src/menu_tiles.asm keeps
the text tiles outside battles up to date. No colour changes.
"""

import argparse
from hashlib import sha256
from pathlib import Path
import struct

from asm import assemble
from rebuild_t110 import T110
from stage_encode import HOOK_BANKS

T111 = "ca11a27fe7b723cc17ae600f1b8a6ef9f4bbb654b4a552f39a38c35ef008413d"


def near(opcode: int, at: int, to: int, size: int) -> bytes:
    """A near call or jump, or mov bp with a constant, padded with nops."""
    word = to if opcode == 0xBD else to - at - 3 & 65535
    return struct.pack("<BH", opcode, word).ljust(size, b"\x90")


CODE, TARGET, COMPARE = 0xF20, 0x8A8, 0xDB4
RESYNC = 0x17A0
LIST = 0xD200  # the sprite table while it is built
PARTS = {  # source, part: where it goes, end of the free room
    ("ready_tiles", None): (CODE, 0x1000),
    ("ready_tiles", "TARGET"): (TARGET, 0x8E0),
    ("ready_tiles", "COMPARE"): (COMPARE, 0xE00),
    ("ready_tiles", "MOVER"): (0x498, 0x4D0),
    ("ready_tiles", "PUBLISH"): (0x9CC, 0xA00),
    ("menu_tiles", None): (RESYNC, 0x17D0),
}
# Bank 0x34: the builder of the sprite table keeps the old table on the screen.
BUILDER = 0x34FD70
BUILDER_CALLS = {  # offset in bank 0x34: old bytes, new bytes
    0x249: ("e605b000e606", near(0xE8, 0x249, 0xFD70, 6)),
    0x258: ("8b3e3210", near(0xE8, 0x258, 0xFD7E, 4)),
}
# fight_sync.asm: let the interrupt move the tiles before its background work
# whenever they are ready (cmp word [D082],5AB2 / jne), not only before a resync.
SYNC = 0x34FD2C
SYNC_OLD = bytes.fromhex("803e0082007430833e0282007529")
SYNC_NEW = bytes.fromhex("813e82d0b25a752f").ljust(14, b"\x90")
COPIER = 0x3402C0  # template of the copier that the game keeps in RAM
PATCHES = {  # col.asm: offset, old bytes, called or jumped-to address, opcode
    0x240: ("fc31c08ed88ec0", CODE, 0xE9),
    0x503: ("8cd08ed831c08ec0", CODE + 3, 0xE8),
    0x294: ("30e4c1e00989c5", LIST, 0xBD),  # mov bp,: contexts come from the new table
    0x327: ("803e008200", RESYNC, 0xE8),
    0x32E: ("fe0e0082", None, 0x90),
    0x541: ("56b90800f3a75e7503e9b500", COMPARE, 0xE9),
    0x56B: ("89dfc1e70581c70070", TARGET, 0xE8),
}


def patch(bank: bytearray) -> None:
    for (source, part), (at, end) in PARTS.items():
        data = assemble(source, {part: 1} if part else None)[0]
        if set(bank[at:end]) != {255} or at + len(data) > end:
            raise ValueError(f"no room at {at:04X}")
        bank[at : at + len(data)] = data
    for at, (before, to, opcode) in PATCHES.items():
        old = bytes.fromhex(before)
        if bank[at : at + len(old)] != old:
            raise ValueError(f"unexpected code at {at:04X}")
        bank[at : at + len(old)] = near(opcode, at, to, len(old)) if to else b"\x90" * len(old)


def build(rom: bytes) -> bytes:
    if sha256(rom).hexdigest() != T110:
        raise ValueError("expected T110")
    result = bytearray(rom)
    for k in HOOK_BANKS:
        bank = result[k << 16 : (k + 1) << 16]
        patch(bank)
        result[k << 16 : (k + 1) << 16] = bank
    old, new = (assemble(n)[0] for n in ("copier", "copier_skip"))
    if rom[COPIER : COPIER + 84] != old or len(new) != 84:
        raise ValueError("unexpected copier")
    result[COPIER : COPIER + 84] = new
    if rom[SYNC : SYNC + 14] != SYNC_OLD:
        raise ValueError("unexpected wait")
    result[SYNC : SYNC + 14] = SYNC_NEW
    code = assemble("ready_tiles", {"BUILDER": 1})[0]
    if set(rom[BUILDER : BUILDER + 0x20]) != {255} or len(code) > 0x20:
        raise ValueError("no room in bank 0x34")
    result[BUILDER : BUILDER + len(code)] = code
    for at, (before, after) in BUILDER_CALLS.items():
        at += 0x340000
        if rom[at : at + len(after)] != bytes.fromhex(before):
            raise ValueError(f"unexpected code at {at:06X}")
        result[at : at + len(after)] = after
    struct.pack_into("<H", result, len(result) - 2, sum(result[:-2]) & 65535)
    digest = sha256(result).hexdigest()
    print(digest, "matches T111" if digest == T111 else "differs from T111")
    return bytes(result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("t110", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    a.output.write_bytes(build(a.t110.read_bytes()))
