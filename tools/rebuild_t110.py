"""Clothes and accessories that no longer look like skin.

Input is T108, with the poses of T109 and the tiles of repaint_colours.py. The
tables are full, so all rows compete for the room: frames in the captures times
the pixels that change against the plain conversion. The gloves of Gouki leave
the browns of the skin.
"""

import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
import pickle
import struct

import numpy as np

from check_t101 import catalogue
from fighter_contexts import T105_CONTEXTS
from portrait_colours import FIGHTERS
from pose_colours import read, specs
from rebuild_t105 import plain
from rebuild_t107 import bitmap
from rebuild_t108 import BANK, T108, portrait_bank, second_table
from rebuild_t109 import place, shown, write_code, write_first, write_second
from stage_encode import HOOK_BANKS

T110 = "a1a181d8fcd40f9a999880f7abbcd35840cdfcbefaeef0b99d0290085c067df7"
KEEP = 2000  # extra points for the rows of T108 (basic moves) and hand edits
PALETTES = {"GOUKI": {13: "934", 14: "612", 15: "301"}}


def pixels(a: bytes, b: bytes) -> int:
    """Pixels that differ between two planar 4bpp tiles."""
    bits = np.frombuffer(a, "u1") ^ np.frombuffer(b, "u1")
    return int(np.unpackbits(bits).reshape(8, 4, 8).any(1).sum())


def count(captures: list[dict]) -> Counter:
    """Frames of every (tile, context) in the captures of whole poses."""
    frames = Counter()
    for capture in captures:
        for (k, cells), (n, *_) in capture.items():
            for *_, raw in cells:
                frames[raw, T105_CONTEXTS[FIGHTERS[k]]] += n
    return frames


def rank(old: dict, poses: dict, painted: dict, frames: Counter) -> dict:
    """{(raw, context): (output, points)} of every row that changes a colour."""
    rows, kept = dict(old), set(old)
    for source in (poses, painted):
        for actor, tiles in source.items():
            for raw, (out, _) in tiles.items():
                at = raw, T105_CONTEXTS[actor]
                if source is painted or at not in old:
                    rows[at] = out
                if source is painted:
                    kept.add(at)
    result = {}
    for (raw, context), out in rows.items():
        if out == plain(raw) and (context == 255 or (raw, 255) not in rows):
            continue
        n = sum(frames[raw, c] for c in T105_CONTEXTS.values() if context in (255, c))
        points = n * pixels(out, plain(raw)) + KEEP * ((raw, context) in kept)
        result[raw, context] = out, points
    return result


def recolour(rom: bytearray) -> None:
    """Change the palettes, in the hook banks and for the small fighters."""
    for actor, colours in PALETTES.items():
        before = specs()[actor]["palette"]
        after = [colours.get(i, c) for i, c in enumerate(before)]
        old, new = (
            struct.pack("<16H", *[int(c, 16) for c in p]) for p in (before, after)
        )
        for k in (*HOOK_BANKS, BANK):
            at = rom.find(old, k << 16, (k + 1) << 16)
            if at < 0 or rom.find(old, at + 1, (k + 1) << 16) >= 0:
                raise ValueError(f"palette of {actor} not found once in bank {k:02X}")
            rom[at : at + 32] = new


def build(
    rom: bytes, portraits: list, poses: dict, painted: dict, captures: list[dict]
) -> bytes:
    if sha256(rom).hexdigest() != T108:
        raise ValueError("expected T108")
    old = catalogue(rom, compact=True) | second_table(rom)
    rows = rank(old, poses, painted, count(captures))
    first, second, _ = place({}, {}, rows)
    print(len(rows), "rows wanted,", len(first) + len(second), "placed")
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
    recolour(result)
    struct.pack_into("<H", result, len(result) - 2, sum(result[:-2]) & 65535)
    data = bytes(result)
    for rows in (first, second):
        for (raw, context), out in rows.items():
            if shown(data, raw, 0 if context == 255 else context) != out:
                raise ValueError("wrong row")
    lost = [
        (actor, raw.hex())
        for actor, tiles in painted.items()
        for raw, (out, _) in tiles.items()
        if shown(data, raw, T105_CONTEXTS[actor]) != out
    ]
    print(len(lost), "repainted tiles without a row", lost[:4])
    digest = sha256(data).hexdigest()
    print(digest, "matches T110" if digest == T110 else "differs from T110")
    return data


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("t108", type=Path)
    p.add_argument("portraits", type=Path, help="portrait_colours.py output")
    p.add_argument("poses", type=Path, help="battle_colours.py output")
    p.add_argument("painted", type=Path, help="repaint_colours.py output")
    p.add_argument("output", type=Path)
    p.add_argument("captures", type=Path, nargs="+", help="captures of whole poses")
    a = p.parse_args()
    portraits = pickle.loads(a.portraits.read_bytes())
    poses, painted = read(a.poses), read(a.painted)
    captures = [pickle.loads(f.read_bytes()) for f in a.captures]
    a.output.write_bytes(
        build(a.t108.read_bytes(), portraits, poses, painted, captures)
    )
