"""Room for the colours of every captured tile: an 8 MiB ROM.

Input is T117 with the portraits of rebuild_t119.py. The second colour table moves
from four banks to the 64 new ones below the old ROM (80 to BF for the program):
bank = hash bits 15..10, group = hash bits 5..0. Its row format stays. New rows go
there; a repainted tile with a row in the first table is changed in place. "swap" of
data/palettes/t132.json also holds for the rows of a fighter that no capture shows.
"""

import argparse
import hashlib
import json
import struct
from collections import defaultdict
from pathlib import Path

import numpy as np
from fighter_contexts import T105_CONTEXTS
from pose_colours import pack, planes, read
from rebuild_t104 import PREFIX, TABLE
from rebuild_t105 import plain
from rebuild_t107 import BITS, HASHES, MORE
from rebuild_t109 import FIRST, ROWS, SECOND, SECOND_ROOM, key
from stage_encode import HOOK_BANKS

SIZE = 1 << 22
SMALL = 9  # bank with the same search for the small fighters
OLD = bytes.fromhex("88f0c0e80604c5e6")  # mov al,dh / shr al,6 / add al,C5 / out
NEW = bytes.fromhex("88f0c0e8020480e6")  # mov al,dh / shr al,2 / add al,80 / out
GROUP = bytes.fromhex("88f383e33fd1e3")  # mov bl,dh / and bx,63 / shl bx,1
LOW = bytes.fromhex("88d383e33fd1e3")  # mov bl,dl ...


def swapped(out: bytes, pairs: list) -> bytes:
    colours = np.arange(16)
    for old, new in pairs:
        colours[old] = new
    return pack(colours[planes(out)])


def second_rows(rom: bytes) -> list[tuple]:
    """(hash, check, fighter, colours) of the table in banks 05 to 08."""
    rows = []
    for bank in range(MORE, MORE + 4):
        data = rom[bank << 16 : (bank + 1) << 16]
        count = (struct.unpack_from("<H", data, 128)[0] - HASHES) // 2
        for i in range(count):
            h = struct.unpack_from("<H", data, HASHES + 2 * i)[0]
            check, context, _, out = SECOND.unpack_from(data, ROWS + i * SECOND.size)
            rows.append((h, check, context, out))
    return rows


def first_rows(rom: bytes) -> dict:
    """{(hash, check, fighter): (offset, colours)} of the tables in banks 10 to 1F."""
    rows = {}
    for bank in range(16, 32):
        base = bank << 16 | TABLE
        for i in range(struct.unpack_from("<H", rom, base + 4)[0]):
            at = base + 6 + i * FIRST.size
            h, check, context, _, out = FIRST.unpack_from(rom, at)
            rows[h, check, context] = at + FIRST.size - 32, out
    return rows


def table(rows: list[tuple]) -> bytes:
    """The 64 new banks."""
    banks = defaultdict(list)
    for row in rows:
        banks[row[0] >> 10].append(row)
    result = b""
    for bank in range(64):
        group = sorted(banks[bank], key=lambda r: (r[0] & 63, r))
        if len(group) > SECOND_ROOM:
            raise ValueError("second table is full")
        keys = [r[0] & 63 for r in group]
        index = [HASHES + 2 * sum(k < n for k in keys) for n in range(65)]
        head = struct.pack(f"<65H{len(group)}H", *index, *[r[0] for r in group])
        body = b"".join(SECOND.pack(check, c, 0, out) for _, check, c, out in group)
        result += head.ljust(ROWS, b"\xff") + body.ljust(65536 - ROWS, b"\xff")
    return result


def shown(rom: bytes, raw: bytes, context: int) -> bytes | None:
    """What the copier finds in the tables, None for the plain conversion."""
    h, check = key(raw)
    old = len(rom) - SIZE
    at = old + ((16 + (h >> 12)) << 16)
    lo, hi = struct.unpack_from("<2H", rom, at + PREFIX + (h >> 8 & 15) * 2)
    for i in range(lo, hi):
        row = FIRST.unpack_from(rom, at + TABLE + 6 + i * FIRST.size)
        if row[0] == h and row[2] in (255, context) and row[1] == check:
            return row[4]
    if not rom[at + BITS + ((h & 0xFFF) >> 3)] >> (h & 7) & 1:
        return None
    at = h >> 10 << 16
    lo, hi = struct.unpack_from("<2H", rom, at + (h & 63) * 2)
    for p in range(lo, hi, 2):
        if struct.unpack_from("<H", rom, at + p)[0] == h:
            i = (p - HASHES) // 2
            row = SECOND.unpack_from(rom, at + ROWS + i * SECOND.size)
            if row[0] == check and row[1] in (255, context):
                return row[3]
    return None


def build(
    rom: bytes,
    new: dict,
    painted: dict,
    alone: tuple = (),
    before: dict | None = None,
    swap: dict | None = None,
) -> bytes:
    """NEW and PAINTED: {fighter: {tile: (colours, frames)}}; PAINTED wins.

    Painted tiles of the fighters ALONE with frames are shown by nobody else: a row for all
    fighters is changed in place, except for tiles that are the same in BEFORE. SWAP:
    {fighter: [[old, new]]} for all rows of that fighter that are not repainted."""
    before = before or {}
    if len(rom) != SIZE:
        raise ValueError("expected a 4 MiB ROM")
    unchanged = {
        actor: {
            r for r, v in tiles.items() if before.get(actor, {}).get(r, ())[:1] == v[:1]
        }
        for actor, tiles in painted.items()
    }
    first = first_rows(rom)
    second = {(h, check, c): out for h, check, c, out in second_rows(rom)}
    result = bytearray(rom)
    for actor, pairs in (swap or {}).items():
        context = T105_CONTEXTS[actor]
        for at, (place, out) in first.items():
            if at[2] == context:
                out = swapped(out, pairs)
                first[at] = place, out
                result[place : place + 32] = out
        for at, out in second.items():
            if at[2] == context:
                second[at] = swapped(out, pairs)
        for source in (new, painted):
            for raw, (out, frames) in source.get(actor, {}).items():
                if source is new or raw in unchanged[actor]:
                    source[actor][raw] = swapped(out, pairs), frames
    owner, clash, added, moved = {}, 0, 0, 0
    for source in (new, painted):
        for actor, tiles in source.items():
            context = T105_CONTEXTS[actor]
            for raw, (out, frames) in tiles.items():
                h, check = key(raw)
                at = h, check, context
                if owner.setdefault((h, check), raw) != raw:
                    clash += 1
                    continue
                if source is new and (
                    any(
                        (h, check, c) in t
                        for c in (255, context)
                        for t in (first, second)
                    )
                    or out == plain(raw)
                ):
                    continue
                if at in first:
                    place = first[at][0]
                    result[place : place + 32] = out
                    continue
                same = raw in unchanged.get(actor, ())
                mine = actor in alone and frames and not same
                if source is painted and mine and (h, check, 255) in first:
                    place = first[h, check, 255][0]
                    result[place : place + 32] = out
                    continue
                if (h, check, 255) in first:
                    # the row for all moves to the second table, its place is ours
                    place, other = first.pop((h, check, 255))
                    second.setdefault((h, check, 255), other)
                    result[place - 2] = context
                    result[place : place + 32] = out
                    first[at] = place, out
                    moved += 1
                    continue
                added += at not in second
                second[at] = out
    # a row for one fighter has to stand before the row for all
    rows = [(*k, v) for k, v in second.items()]
    print(
        added,
        "new rows,",
        len(first) + len(rows),
        "in all,",
        clash,
        "left out,",
        moved,
        "moved",
    )
    bits = bytearray(65536 // 8)
    for h, *_ in rows:
        bits[h >> 3] |= 1 << (h & 7)
    for k in (*HOOK_BANKS, SMALL):
        base = k << 16
        bank = bytes(result[base : base + 65536])
        if bank.count(OLD) != 1 or bank.count(GROUP, bank.index(OLD)) != 1:
            raise ValueError(f"unexpected search in bank {k:02X}")
        at = bank.index(OLD)
        result[base + at : base + at + len(OLD)] = NEW
        at = bank.index(GROUP, at)
        result[base + at : base + at + len(LOW)] = LOW
        if k != SMALL:
            shard = 0 if k == 13 else k - 16
            result[base + BITS : base + BITS + 512] = bits[shard * 512 :][:512]
    result[MORE << 16 : (MORE + 4) << 16] = b"\xff" * (4 << 16)
    result = bytearray(table(rows)) + result
    result[-6] = 8  # 64 Mbit
    struct.pack_into("<H", result, len(result) - 2, sum(result[:-2]) & 65535)
    data = bytes(result)
    wrong = sum(
        shown(data, raw, T105_CONTEXTS[a]) != out
        for a, tiles in painted.items()
        for raw, (out, _) in tiles.items()
    )
    print(wrong, "repainted tiles without their colours")
    return data


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("rom", type=Path, help="output of rebuild_t119.py")
    p.add_argument("poses", type=Path, help="private CSV: wanted tiles")
    p.add_argument("painted", type=Path, help="private CSV: tiles repainted by hand")
    p.add_argument("output", type=Path)
    p.add_argument("--alone", nargs="*", default=[], help="see build()")
    p.add_argument("--swap", type=Path, help="data/palettes/t132.json")
    p.add_argument("--before", type=Path, help="painted CSV before repaint_heads.py")
    a = p.parse_args()
    a.output.write_bytes(
        build(
            a.rom.read_bytes(),
            read(a.poses),
            read(a.painted),
            tuple(a.alone),
            read(a.before) if a.before else None,
            {
                actor: v["swap"]
                for actor, v in json.loads(a.swap.read_text()).items()
                if v["swap"]
            }
            if a.swap
            else None,
        )
    )
    print(hashlib.sha256(a.output.read_bytes()).hexdigest())
