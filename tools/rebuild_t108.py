"""Colour the portraits and the small fighters outside battles.

Input is T107. The portrait tiles, their tables and portraits.asm go to bank 09.
The winner screen shows its speech balloon in every frame instead of every
second one, so the quote can be read.
"""

import argparse
from hashlib import sha256
from pathlib import Path
import pickle
import struct

from asm import assemble
from check_t101 import catalogue
from class_table import hash16
from fighter_contexts import T105_CONTEXTS
from pose_colours import read, specs
from portrait_colours import FIGHTERS
from rebuild_t104 import PREFIX, TABLE
from rebuild_t105 import plain
from rebuild_t107 import BITS, BODY, HASHES, LOOKUP, MORE, ROWS, T107, TILES
from rebuild_t107 import bitmap, write_more
from stage_encode import HOOK_BANKS

T108 = "24d49740073ab1d3b6819b6ea6eca11295acfff0075a6c8af93d3a218722905b"
BANK, DATA = 9, 0x800
DONE, STUB, ROWS_AT = 0x1F1, 0x4D0, 0x85A
FIGHTER_ROWS = 0xE00  # 24 bytes each in the hook banks, in the game's order
MARKS = 60, 90  # numbers of two tiles that tell all twelve portraits apart
BALLOON = 0x3D8F85  # jc: draw the balloon only when the frame counter is odd
# winner, versus left, versus right, select: first slot; bit 0 cropped, bit 1 flipped
GROUPS = (118, 2), (141, 1), (261, 3), (299, 0)


def second_table(rom: bytes) -> dict:
    rows = {}
    for bank in range(MORE, MORE + 4):
        data = rom[bank << 16 : (bank + 1) << 16]
        count = (struct.unpack_from("<H", data, 128)[0] - HASHES) // 2
        for i in range(count):
            row = data[ROWS + 50 * i :][:50]
            rows[row[:16], row[16]] = row[18:]
    return rows


def portrait_bank(portraits: list, options: dict = {}) -> bytes:
    """Tables, then the portraits, behind portraits.asm."""
    data = bytearray()
    at = {}

    def add(name: str, blob: bytes) -> int:
        at.setdefault(name, DATA + len(data))
        data.extend(blob)
        return DATA + len(data) - len(blob)

    def words(name: str, values) -> int:
        return add(name, struct.pack(f"<{len(values)}H", *values))

    words("BASES", [g[0] for g in GROUPS])
    words("KINDS", [g[1] for g in GROUPS])
    words("COUNTS", [len(p["tiles"]) for p in portraits])
    words("CROP_COUNTS", [len(p["crop"]) for p in portraits])
    add("CONTEXTS", bytes(T105_CONTEXTS[f] for f in FIGHTERS))
    words(
        "MARKS",
        [hash16(p["source"][m]) for p in portraits for m in MARKS],
    )
    words(
        "CROP_MARKS",
        [hash16(p["source"][p["crop"][m]]) for p in portraits for m in MARKS],
    )
    words("MARK_CELLS", [MARKS[0] | p["rows"][MARKS[0]] << 9 for p in portraits])
    words("CROP_CELLS", [MARKS[0] | p["crop_rows"][MARKS[0]] << 9 for p in portraits])
    second = [p["second"] for p in portraits]
    words("SECOND_CELLS", [s[0] | s[1] << 9 if s else 0 for s in second])
    words(
        "CROP_SECOND_CELLS",
        [
            p["crop"].index(s[0]) | s[1] << 9 if s and s[0] in p["crop"] and p.get("crop_second", True)
            else 0
            for p, s in zip(portraits, second)
        ],
    )
    for p in portraits:
        words("PORTRAIT_COLOURS", p["palette"])
    for f in FIGHTERS:
        words("FIGHTERS", [int(c, 16) for c in specs()[f]["palette"]])
    pointers = [add("LISTS", bytes(p["crop"])) for p in portraits]
    words("CROPS", pointers)
    pointers = [words("H", [hash16(s) for s in p["source"]]) for p in portraits]
    words("HASHES", pointers)
    start = DATA + len(data) + 24
    pointers = []
    for p in portraits:
        pointers.append(start)
        start += 32 * len(p["tiles"])
    words("TILES", pointers)
    for p in portraits:
        add("T", b"".join(p["tiles"]))
    defines = {
        "DATA": DATA,
        "MARK1": MARKS[0],
        "MARK2": MARKS[1],
        "RIGHT_BASE": GROUPS[2][0],
        "FIGHTER_ROWS": FIGHTER_ROWS,
        "PREFIX": PREFIX,
        "TABLE": TABLE,
        **at,
        **options,
    }
    code = assemble("portraits", defines)[0]
    print(len(code), "bytes of code,", DATA + len(data), "of the bank")
    return (code.ljust(DATA, b"\xff") + data).ljust(65536, b"\xff")


def write_code(bank: bytearray, bits: bytes) -> None:
    old = assemble("stage_tiles", {"KEEP_COLOURS": 1})[0]
    tiles = assemble("stage_tiles", {"KEEP_COLOURS": 1, "PORTRAITS": 1})[0]
    stub = assemble("portrait_stub")[0]
    rows = assemble("portrait_rows", {"KEEP": BODY, "ROWS_AT": ROWS_AT})[0]
    contexts = [bank[FIGHTER_ROWS + 24 * k + 21] for k in range(12)]
    if (
        bank[TILES : TILES + len(old)] != old
        or TILES + len(tiles) > STUB
        or STUB + len(stub) > 0x500
        or set(bank[TILES + len(old) : 0x500]) != {255}
        or contexts != [T105_CONTEXTS[f] for f in FIGHTERS]
        or set(bank[ROWS_AT : ROWS_AT + len(rows)]) != {255}
        or bank[LOOKUP : LOOKUP + 3] != b"\xe8" + struct.pack("<h", BODY - LOOKUP - 3)
        or bank[DONE : DONE + 6] != bytes.fromhex("b800108ed8cb")
    ):
        raise ValueError("unexpected colour hook")
    bank[TILES : TILES + len(tiles)] = tiles
    bank[STUB : STUB + len(stub)] = stub
    bank[ROWS_AT : ROWS_AT + len(rows)] = rows
    struct.pack_into("<h", bank, LOOKUP + 1, ROWS_AT - LOOKUP - 3)
    bank[DONE : DONE + 3] = b"\xe9" + struct.pack("<h", STUB - DONE - 3)
    bank[BITS : BITS + len(bits)] = bits


def build(rom: bytes, portraits: list, losers: dict) -> bytes:
    if sha256(rom).hexdigest() != T107:
        raise ValueError("expected T107")
    first, more = catalogue(rom, compact=True), second_table(rom)
    known = {raw for raw, _ in [*first, *more]}
    count = len(more)
    for actor, tiles in losers.items():
        for raw, (out, _) in tiles.items():
            if raw not in known and out != plain(raw):
                more[raw, T105_CONTEXTS[actor]] = out
    print(len(more) - count, "new rows for the losers")
    result = bytearray(rom)
    result[MORE << 16 : (MORE + 4) << 16] = b"\xff" * (4 << 16)
    write_more(result, more)
    for k in HOOK_BANKS:
        bank = bytearray(rom[k << 16 : (k + 1) << 16])
        write_code(bank, bitmap(more, 0 if k == 13 else k - 16))
        result[k << 16 : (k + 1) << 16] = bank
    if set(rom[BANK << 16 : (BANK + 1) << 16]) != {255}:
        raise ValueError("occupied bank")
    result[BANK << 16 : (BANK + 1) << 16] = portrait_bank(portraits)
    if rom[BALLOON - 4 : BALLOON + 2] != bytes.fromhex("8bc1d1d8721a"):
        raise ValueError("unexpected winner screen")
    result[BALLOON] = 0xEB
    struct.pack_into("<H", result, len(result) - 2, sum(result[:-2]) & 65535)
    data = bytes(result)
    if catalogue(data, compact=True) != first or second_table(data) != more:
        raise ValueError("catalogue mismatch")
    digest = sha256(data).hexdigest()
    print(digest, "matches T108" if digest == T108 else "differs from T108")
    return data


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("t107", type=Path)
    p.add_argument("portraits", type=Path, help="portrait_colours.py output")
    p.add_argument("losers", type=Path, help="loser_colours.py output")
    p.add_argument("output", type=Path)
    a = p.parse_args()
    portraits = pickle.loads(a.portraits.read_bytes())
    a.output.write_bytes(build(a.t107.read_bytes(), portraits, read(a.losers)))
