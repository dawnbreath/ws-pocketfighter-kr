"""Keep fighter colours through a round end and colour the falling gems.

Input is T106 revision 5. The HUD names identify the fighters, and a round end
removes them; round_end.asm remembers the last pair while the battle map stays.
Gems are 16 by 16 sprites in palette row 15. Each shape gets its Saturn gauge
colour: squares red, diamonds yellow, circles blue.
"""

import argparse
from hashlib import sha256
from pathlib import Path
import struct

import numpy as np

from asm import assemble
from check_t101 import catalogue
from class_table import CONTEXT_RECORD, HEADER, hash16
from fighter_contexts import T105_CONTEXTS
from pose_colours import pack, planes, read
from rebuild_t104 import PREFIX, TABLE
from rebuild_t105 import plain
from sharded_colour_table import context_prefix_index
from stage_encode import HOOK_BANKS

T106 = "e7e08889f6a1569ed45a5ea40a67c7309e2bda27b9f76395d258f769d13aceb8"
T107 = "961d38add61605805b49ad0595e985369e9c27cbb6701fbf43e3191b8ab97012"
TILES, ENTRY, BODY = 0x3F0, 0x341, 0x720
LOOKUP, PALETTES = 0xF2, 0x1EE
PLAIN, DONE, LOOKUP2, BITS = 0x5E8, 0x602, 0x900, 0xA00
MORE, HASHES, ROWS = 5, 130, 0xC00  # banks 05 to 08
PORTRAIT = 0x1440
GEM_AT, GEM_COLOURS = 0x8E0, (  # row 15, colours 5 to 15
    *(0xF98, 0xE12, 0x801),  # red squares: light, main, edge
    *(0xFE8, 0xFB0, 0xA50),  # yellow diamonds
    *(0x9DF, 0x27F, 0x139),  # blue circles
    *(0xDDE, 0x99B),  # the edge-on frame that both others share
)
GEMS = 0x2C1390  # eight frames, two tiles wide; the lower halves follow at +256
# light, main and edge colour of each frame: index into row 15
SHADES = [(5, 6, 7)] * 3 + [(8, 9, 10)] * 2 + [(14, 15, 2)] + [(11, 12, 13)] * 2


def gems(rom: bytes) -> dict[bytes, bytes]:
    rows = {}
    for frame, (light, main, edge) in enumerate(SHADES):
        at = [GEMS + frame * 32 + d for d in (0, 16, 256, 272)]
        raw = [rom[a : a + 16] for a in at]
        q = [planes(r) for r in raw]
        t = np.block([[q[0], q[1]], [q[2], q[3]]])
        solid = np.pad(t > 0, 1)
        inside = solid[:-2, 1:-1] & solid[2:, 1:-1] & solid[1:-1, :-2] & solid[1:-1, 2:]
        out = np.choose(t, [0, 1, light, np.where(inside, main, edge)]).astype("u1")
        for k, r in enumerate(raw):
            y, x = k // 2 * 8, k % 2 * 8
            if rows.setdefault(r, value := pack(out[y : y + 8, x : x + 8])) != value:
                raise ValueError("gem tile shared by two shapes")
    return rows


def fits(old: dict, gem: dict, poses: dict) -> tuple[dict, dict]:
    """Gems and round-end tiles go to the second table; the first keeps the rest."""
    kept = {key: out for key, out in old.items() if key[0] not in gem}
    known = {raw for raw, _ in kept}
    more = {(raw, 255): out for raw, out in gem.items()}
    for actor, tiles in poses.items():
        for raw, (out, _) in tiles.items():
            if raw not in known and raw not in gem and out != plain(raw):
                more[raw, T105_CONTEXTS[actor]] = out
    return kept, more


def write_more(result: bytearray, rows: dict) -> None:
    """See more_colours.asm for the layout."""
    for part in range(4):
        at = (MORE + part) << 16
        if set(result[at : at + 65536]) != {255}:
            raise ValueError("occupied bank")
        group = sorted(
            (hash16(raw), raw, context, out)
            for (raw, context), out in rows.items()
            if hash16(raw) >> 14 == part
        )
        if HASHES + 2 * len(group) > ROWS or ROWS + 50 * len(group) > 65536:
            raise ValueError("second table is full")
        keys = [h >> 8 & 63 for h, *_ in group]
        index = [HASHES + 2 * sum(k < n for k in keys) for n in range(65)]
        head = struct.pack(f"<65H{len(group)}H", *index, *[h for h, *_ in group])
        body = b"".join(raw + bytes([c, 0]) + out for _, raw, c, out in group)
        result[at : at + len(head)] = head
        result[at + ROWS : at + ROWS + len(body)] = body


def write_table(bank: bytearray, rows: dict, shard: int) -> None:
    count = HEADER.unpack_from(bank, TABLE)[1]
    end = TABLE + HEADER.size + count * CONTEXT_RECORD.size
    records = sorted(
        (hash16(raw), raw, context, 0, out)
        for (raw, context), out in rows.items()
        if hash16(raw) >> 12 == shard
    )
    table = HEADER.pack(b"CTB4", len(records))
    table += b"".join(CONTEXT_RECORD.pack(*r) for r in records)
    table += bytes(bank[end : end + 64])
    bank[PREFIX:TABLE] = context_prefix_index(table).ljust(TABLE - PREFIX, b"\xff")
    bank[TABLE:] = table.ljust(65536 - TABLE, b"\xff")


def bitmap(rows: dict, shard: int) -> bytes:
    """One bit per hash of the shard, set when the second table has a row."""
    bits = bytearray(512)
    for raw, _ in rows:
        h = hash16(raw)
        if h >> 12 == shard:
            bits[(h & 0xFFF) >> 3] |= 1 << (h & 7)
    return bytes(bits)


def write_code(bank: bytearray, bits: bytes) -> None:
    old = assemble("stage_tiles")[0]
    tiles = assemble("stage_tiles", {"KEEP_COLOURS": 1})[0]
    target = PALETTES + 3 + struct.unpack_from("<h", bank, PALETTES + 1)[0]
    body = assemble("round_end", {"FIGHTER_PALETTES": target, "GEM_COLOURS": GEM_AT})[0]
    more = assemble(
        "more_colours",
        {
            "MORE_BANK": 0xC0 + MORE,
            "MORE_BITS": BITS,
            "DONE": DONE,
        },
    )[0]
    grown = bytes(bank[TILES + len(old) : TILES + len(tiles)])
    gem = struct.pack("<11H", *GEM_COLOURS)
    if (
        bank[TILES : TILES + len(old)] != old
        or TILES + len(tiles) > 0x500
        or bank[LOOKUP : LOOKUP + 6] != bytes.fromhex("c70668fd000c")
        or bank[PALETTES] != 0xE8
        or bank[PLAIN : PLAIN + 12] != bytes.fromhex("b90800adab31c0abe2f9eb0e")
        or DONE != PLAIN + 26
        or set(bank[GEM_AT : BITS + len(bits)]) != {255}
        or set(grown) | set(bank[BODY : BODY + len(body)]) != {255}
    ):
        raise ValueError("unexpected colour hook")
    colours = BODY + body.index(b"\xc3\xa3\x8c\x83\xc3") + 5
    bank[TILES : TILES + len(tiles)] = tiles
    bank[BODY : BODY + len(body)] = body
    bank[LOOKUP2 : LOOKUP2 + len(more)] = more
    bank[GEM_AT : GEM_AT + len(gem)] = gem
    bank[BITS : BITS + len(bits)] = bits
    bank[PLAIN : PLAIN + 3] = b"\xe9" + struct.pack("<h", LOOKUP2 - PLAIN - 3)
    bank[LOOKUP : LOOKUP + 6] = (
        b"\xe8" + struct.pack("<h", BODY - LOOKUP - 3) + b"\x90" * 3
    )
    struct.pack_into("<h", bank, PALETTES + 1, colours - PALETTES - 3)


def build(rom: bytes, poses: dict) -> bytes:
    if sha256(rom).hexdigest() != T106:
        raise ValueError("expected T106 revision 5")
    rows, more = fits(catalogue(rom, compact=True), gems(rom), poses)
    print(len(more), "rows in the second table")
    result = bytearray(rom)
    write_more(result, more)
    for k in HOOK_BANKS:
        bank = bytearray(rom[k << 16 : (k + 1) << 16])
        shard = 0 if k == 13 else k - 16
        write_table(bank, rows, shard)
        write_code(bank, bitmap(more, shard))
        # Win portraits mix three palette rows inside one drawing. Their shades
        # are steps of one scale, so give all three the same skin ramp.
        ramp = bytes(bank[PORTRAIT : PORTRAIT + 16])
        bank[PORTRAIT + 16 : PORTRAIT + 48] = ramp * 2
        result[k << 16 : (k + 1) << 16] = bank
    struct.pack_into("<H", result, len(result) - 2, sum(result[:-2]) & 65535)
    data = bytes(result)
    if catalogue(data, compact=True) != rows:
        raise ValueError("catalogue mismatch")
    digest = sha256(data).hexdigest()
    print(digest, "matches T107" if digest == T107 else "differs from T107")
    return data


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("t106", type=Path)
    p.add_argument("poses", type=Path, help="round_end_colours.py output")
    p.add_argument("output", type=Path)
    a = p.parse_args()
    a.output.write_bytes(build(a.t106.read_bytes(), read(a.poses)))
