"""Shared trouser and jacket panels. Group 1 selects each fighter's own gi."""

from collections import Counter, defaultdict
import csv
from pathlib import Path
from hashlib import sha256
import numpy as np
from rebuild_t101 import TILE, decode, encode, flip, eligible

KARATE = {"RYU", "DAN", "KEN", "GOUKI"}

# Inclusive y limits from each opaque bounding box plus an optional right limit.
# Raised feet, fists, hair and bare ankles stay in the original material.
PANELS = {
    ("RYU", "ra", 4): (21, 29),
    ("RYU", "ra", 32): (23, 37),
    ("RYU", "ra", 46): (24, 38, 25),
    ("RYU", "ra", 52): (20, 29, 33),
    ("RYU", "ra", 66): (21, 30),
    ("RYU", "upra", 6): (23, 41),
    ("RYU", "uppera", 4): (21, 32),
    ("RYU", "uppera", 16): (16, 26),
    ("RYU", "uppera", 22): (19, 31, 42),
    ("RYU", "uppera", 30): (19, 27, 34),
    ("RYU", "rusha", 12): (16, 29),
    ("RYU", "rusha", 52): (13, 25, 26),
    ("RYU", "rusha", 62): (15, 27, 26),
    ("RYU", "upperb", 12): (20, 32),
    ("RYU", "upperb", 16): (17, 29),
    ("RYU", "upperb", 22): (18, 32),
    ("RYU", "upperb", 28): (27, 45),
    ("RYU", "upperb", 50): (23, 43),
    ("RYU", "upperb", 70): (20, 35),
    ("RYU", "rushb", 34): (20, 32, 15),
    ("RYU", "rushb", 40): (22, 31, 23),
    ("RYU", "rushb", 50): (19, 29),
    ("RYU", "rushb", 58): (18, 32),
    ("RYU", "both", 4): (19, 29),
    ("RYU", "both", 12): (20, 30, 23),
    ("RYU", "chain", 8): (20, 33),
    ("RYU", "chain", 12): (21, 34),
    ("RYU", "chain", 20): (20, 33),
    ("RYU", "chain", 24): (20, 33),
    ("RYU", "counter", 52): (20, 33),
    ("RYU", "croucha", 18): (18, 30, 28),
    ("RYU", "crouchb", 28): (17, 27, 22),
    ("DAN", "ra", 32): (19, 30, 40),
    ("GOUKI", "upra", 7): (21, 39),
    ("GOUKI", "uppera", 19): (18, 32, 43),
    ("GOUKI", "upperb", 11): (18, 30),
    ("GOUKI", "upperb", 15): (18, 32),
    ("GOUKI", "upperb", 21): (20, 35),
    ("GOUKI", "upperb", 27): (27, 46),
}


def panels(data: bytes, area: tuple) -> dict:
    rows = list(TILE.iter_unpack(data))
    canvas = np.zeros((264, 264), "u1")
    for x, y, f, raw, _ in rows:
        canvas[y : y + 8, x : x + 8] |= flip(decode(raw), f)
    yy, xx = np.where(canvas)
    a, b, *right = area
    y0, x0 = int(yy.min()), int(xx.min())
    canvas.fill(0)
    canvas[y0 + a : y0 + b + 1, x0 : x0 + right[0] + 1 if right else None] = 1
    result = {}
    for x, y, f, raw, _ in rows:
        src = decode(raw)
        if eligible(src):
            part = flip(canvas[y : y + 8, x : x + 8], f)
            result[raw] = encode(np.where(src, src + 4 * part, 0))
    return result


def shared_gi(dense: Path, contact: Path, owners: dict) -> dict:
    votes = defaultdict(Counter)
    found = set()
    for root in (dense, contact):
        for name in sorted(KARATE):
            folder = root / "player" / name
            for r in csv.DictReader((folder / "samples.csv").read_text().splitlines()):
                key = name, r["mode"], int(r["frame"])
                if key not in PANELS:
                    continue
                data = (folder / (r["pose"] + ".bin")).read_bytes()
                if sha256(data).hexdigest() != r["pose"]:
                    raise ValueError("bad gi drawing")
                found.add(key)
                for raw, out in panels(data, PANELS[key]).items():
                    if len(owners[raw]) >= 2 and owners[raw] <= KARATE:
                        votes[raw][out] += 1
    if found != set(PANELS):
        raise ValueError("missing gi drawing")
    return votes
