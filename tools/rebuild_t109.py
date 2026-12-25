"""Shorter colour table rows, and colours for the attack and hit poses.

Input is T108. Both tables kept the 16-byte source of every tile next to its
hash. T109 keeps the sum of its eight words and the last one instead, and the
freed space holds the new poses. The most frequent tiles go in first if not all
fit.
"""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import pickle
import struct

from asm import assemble
from check_t101 import catalogue
from class_table import hash16
from fighter_contexts import T105_CONTEXTS
from pose_colours import read
from rebuild_t104 import PREFIX, TABLE
from rebuild_t105 import plain
from rebuild_t107 import BITS, DONE, HASHES, LOOKUP2, MORE, bitmap
from rebuild_t108 import BANK, T108, portrait_bank, second_table
from stage_encode import HOOK_BANKS

T109 = "9b981bc6ff998420a8271b1023ec080c58297be5104a4169a975893db2e0f9de"
FIRST = struct.Struct("<H4sBB32s")
SECOND = struct.Struct("<4sBB32s")
FIRST_ROOM = (65536 - TABLE - 6) // FIRST.size
SECOND_ROOM = (65536 - HASHES) // (2 + SECOND.size)
ROWS = HASHES + 2 * SECOND_ROOM
SAME = 0x880
if ROWS != 0xD48:
    raise ValueError("ROWS differs from more_colours.asm")
PATCHES = {  # col.asm: offset, old bytes, new bytes
    0x592: ("6bdd34", "6bdd28"),
    0x5A7: ("6bdd34", "6bdd28"),
    0x5C0: ("2e8a4612", "2e8a4606"),
    # call same_tile.asm (0880) instead of repe cmpsw, then on to the je
    0x5CF: ("065657510e078d7e02b90800f3a7595f5e07", "e8ae02eb0d" + "90" * 13),
    0x5E3: ("83c534", "83c528"),
    0x5F4: ("83c514", "83c508"),
}


def key(raw: bytes) -> tuple[int, bytes]:
    """All that the short rows keep of a tile."""
    total = sum(struct.unpack("<8H", raw)) & 65535
    return hash16(raw), struct.pack("<H", total) + raw[14:]


def place(old_first: dict, old_second: dict, new: dict) -> tuple[dict, dict, int]:
    """Sort the rows into the tables. NEW: {(raw, context): (output, frames)}."""
    tables = dict(old_first), dict(old_second)
    where = {raw: t for t, rows in enumerate(tables) for raw, _ in rows}
    # Two tiles that the short rows cannot tell apart keep the plain conversion.
    count = Counter(key(raw) for raw in where)
    clash = {raw for raw in where if count[key(raw)] > 1}
    for rows in tables:
        for raw, context in [k for k in rows if k[0] in clash]:
            del rows[raw, context]
    print(len(clash), "old tiles left out")
    keys = {key(raw): raw for raw in where}
    used = [Counter(), Counter()]
    for t, rows in enumerate(tables):
        for raw, _ in rows:
            used[t][hash16(raw) >> (12, 14)[t]] += 1
    groups, weight = defaultdict(dict), Counter()
    for (raw, context), (out, frames) in new.items():
        if (raw, context) not in tables[0] and (raw, context) not in tables[1]:
            groups[raw][context] = out
            weight[raw] += frames
    left = 0
    for raw in sorted(groups, key=lambda r: (-weight[r], r)):
        h, n = hash16(raw), len(groups[raw])
        free = [
            FIRST_ROOM - used[0][h >> 12] - n,
            SECOND_ROOM - used[1][h >> 14] - n,
        ]
        t = where.get(raw, 0 if free[0] > free[1] else 1)
        if free[t] < 0 or keys.setdefault(key(raw), raw) != raw:
            left += weight[raw]
            continue
        used[t][h >> (12, 14)[t]] += n
        for context, out in groups[raw].items():
            tables[t][raw, context] = out
    return *tables, left


def write_first(bank: bytearray, rows: dict, shard: int) -> None:
    records = sorted(
        (hash16(raw), context, key(raw)[1], out)
        for (raw, context), out in rows.items()
        if hash16(raw) >> 12 == shard
    )
    groups = [h >> 8 & 15 for h, *_ in records]
    index = struct.pack("<17H", *[sum(g < n for g in groups) for n in range(17)])
    body = b"CTB5" + struct.pack("<H", len(records))
    body += b"".join(FIRST.pack(h, m, c, 0, out) for h, c, m, out in records)
    bank[PREFIX:TABLE] = index.ljust(TABLE - PREFIX, b"\xff")
    bank[TABLE:] = body.ljust(65536 - TABLE, b"\xff")


def write_second(result: bytearray, rows: dict) -> None:
    for part in range(4):
        group = sorted(
            (hash16(raw), raw, context, out)
            for (raw, context), out in rows.items()
            if hash16(raw) >> 14 == part
        )
        keys = [h >> 8 & 63 for h, *_ in group]
        index = [HASHES + 2 * sum(k < n for k in keys) for n in range(65)]
        head = struct.pack(f"<65H{len(group)}H", *index, *[h for h, *_ in group])
        body = b"".join(SECOND.pack(key(raw)[1], c, 0, out) for _, raw, c, out in group)
        if len(group) > SECOND_ROOM:
            raise ValueError("second table is full")
        at = (MORE + part) << 16
        result[at : at + 65536] = head.ljust(ROWS, b"\xff") + body.ljust(
            65536 - ROWS, b"\xff"
        )


def shown(rom: bytes, raw: bytes, context: int) -> bytes | None:
    """What the copier finds in the tables, None for the plain conversion."""
    h, check = key(raw)
    at = (16 + (h >> 12)) << 16
    lo, hi = struct.unpack_from("<2H", rom, at + PREFIX + (h >> 8 & 15) * 2)
    for i in range(lo, hi):
        row = FIRST.unpack_from(rom, at + TABLE + 6 + i * FIRST.size)
        if row[0] == h and row[2] in (255, context) and row[1] == check:
            return row[4]
    at = (MORE + (h >> 14)) << 16
    lo, hi = struct.unpack_from("<2H", rom, at + (h >> 8 & 63) * 2)
    for p in range(lo, hi, 2):
        if struct.unpack_from("<H", rom, at + p)[0] == h:
            i = (p - HASHES) // 2
            row = SECOND.unpack_from(rom, at + ROWS + i * SECOND.size)
            if row[0] == check and row[1] in (255, context):
                return row[3]
    return None


def write_code(bank: bytearray, bits: bytes) -> None:
    names = {"MORE_BANK": 0xC0 + MORE, "MORE_BITS": BITS, "DONE": DONE}
    old = assemble("more_colours", names)[0]
    more = assemble("more_colours", {**names, "SHORT_ROWS": 1})[0]
    same = assemble("same_tile")[0]
    if (
        bank[LOOKUP2 : LOOKUP2 + len(old)] != old
        or LOOKUP2 + len(more) > BITS
        or set(bank[SAME : SAME + len(same)]) != {255}
    ):
        raise ValueError("unexpected second lookup")
    bank[SAME : SAME + len(same)] = same
    bank[LOOKUP2:BITS] = more.ljust(BITS - LOOKUP2, b"\xff")
    for at, (before, after) in PATCHES.items():
        before, after = bytes.fromhex(before), bytes.fromhex(after)
        if bank[at : at + len(before)] != before:
            raise ValueError(f"unexpected copier code at {at:04X}")
        bank[at : at + len(after)] = after
    bank[BITS : BITS + len(bits)] = bits


def build(rom: bytes, portraits: list, poses: dict) -> bytes:
    if sha256(rom).hexdigest() != T108:
        raise ValueError("expected T108")
    old = catalogue(rom, compact=True), second_table(rom)
    new = {
        (raw, T105_CONTEXTS[actor]): row
        for actor, tiles in poses.items()
        for raw, row in tiles.items()
        if row[0] != plain(raw)
    }
    first, second, left = place(*old, new)
    total = sum(n for _, n in new.values())
    print(len(new), "new rows;", len(first) + len(second) - sum(map(len, old)), "fit;")
    print(f"{left / max(total, 1):.2%} of the new tile frames have no room")
    result = bytearray(rom)
    write_second(result, second)
    for k in HOOK_BANKS:
        bank = bytearray(rom[k << 16 : (k + 1) << 16])
        shard = 0 if k == 13 else k - 16
        write_first(bank, first, shard)
        write_code(bank, bitmap(second, shard))
        result[k << 16 : (k + 1) << 16] = bank
    if portrait_bank(portraits) != rom[BANK << 16 : (BANK + 1) << 16]:
        raise ValueError("portraits differ from T108")
    result[BANK << 16 : (BANK + 1) << 16] = portrait_bank(portraits, {"SHORT_ROWS": 1})
    struct.pack_into("<H", result, len(result) - 2, sum(result[:-2]) & 65535)
    data = bytes(result)
    for rows in (first, second):
        for (raw, context), out in rows.items():
            if context != 255 and shown(data, raw, context) != out:
                raise ValueError("wrong row")
            if context == 255 and shown(data, raw, 0) != out:
                raise ValueError("wrong row")
    digest = sha256(data).hexdigest()
    print(digest, "matches T109" if digest == T109 else "differs from T109")
    return data


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("t108", type=Path)
    p.add_argument("portraits", type=Path, help="portrait_colours.py output")
    p.add_argument("poses", type=Path, help="battle_colours.py output")
    p.add_argument("output", type=Path)
    a = p.parse_args()
    portraits = pickle.loads(a.portraits.read_bytes())
    a.output.write_bytes(build(a.t108.read_bytes(), portraits, read(a.poses)))
