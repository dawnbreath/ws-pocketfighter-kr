"""Extend T102 using dense battle and contact observations."""

from collections.abc import Iterator
import argparse, csv
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from rebuild_t101 import (
    TILE,
    consensus,
    encode,
    eligible,
    flip,
    decode,
    hash16,
    install,
    CLASS_TABLE_BASE,
    HEADER,
    CONTEXT_RECORD,
)
from check_t101 import catalogue
from gi_t103 import shared_gi

T102 = "76ebe6e1104256d61110cabc350ec6efe6a6930a6284cd9524150aa8f0fbde84"

# Right-facing opaque bounds. Coordinates follow the pinned capture order.
HEADS = {
    "DAN": [
        (16, 9),
        (15, 10),
        (15, 9),
        (12, 10),
        (12, 10),
        (15, 10),
        (21, 9),
        (29, 10),
        (24, 10),
        (23, 9),
        (16, 9),
    ],
    "GOUKI": [(21, 13)],
    "KEN": [
        (15, 10),
        (15, 10),
        (15, 10),
        (11, 16),
        (15, 10),
        (12, 10),
        (12, 10),
        (15, 10),
        (15, 10),
        (28, 11),
        (0, 0),
        (15, 10),
        (15, 10),
        (16, 10),
        (15, 10),
    ],
    "RYU": [
        (16, 9),
        (17, 10),
        (16, 15),
        (19, 17),
        (13, 20),
        (18, 16),
        (14, 10),
        (14, 10),
        (15, 10),
        (16, 9),
        (14, 10),
        (16, 9),
    ],
    "SAKURA": [(23, 10), (24, 13), (22, 18), (25, 15), (15, 12), (18, 11)],
    "CHUN-LI": [(14, 9), (24, 15)],
    "IBUKI": [
        (65, 10),
        (20, 14),
        (21, 14),
        (16, 13),
        (17, 13),
        (17, 13),
        (17, 13),
        (17, 13),
        (20, 11),
    ],
    "LEI-LEI": [
        (14, 18),
        (15, 18),
        (15, 18),
        (16, 17),
        (15, 17),
        (17, 16),
        (19, 16),
        (19, 16),
        (19, 16),
    ],
    "TABASA": [
        (21, 21),
        (21, 21),
        (21, 21),
        (21, 21),
        (21, 21),
        (26, 33),
        (29, 33),
        (24, 20),
        (23, 20),
        (19, 31),
        (33, 32),
        (33, 31),
    ],
    "ZANGIEF": [(15, 9)],
}


def mask(name: str, i: int, w: int, h: int) -> np.ndarray:
    im = Image.new("L", (w, h))
    d = ImageDraw.Draw(im)
    x, y = HEADS[name][i - 1]

    def rect(g, a, b, c, e):
        d.rectangle((a, b, c, e), g)

    def oval(g, u, v, r, s):
        d.ellipse((u - r, v - s, u + r, v + s), g)

    def head(g):
        oval(g, x, y - 2, 10, 9)
        oval(0, x + 1, y + 3, 6, 6)

    if name in ("RYU", "KEN", "DAN", "GOUKI"):
        rect(1, 0, 0, w, h - 6)
        if name == "DAN":
            rect(2, 0, 0, x - 6, y + 3)
            if i in (8, 9, 10):
                rect(0, x + 10, 0, w, h)
            if i == 11:
                rect(0, 26, 0, w, h)
        if name == "GOUKI":
            oval(3, x - 3, y + 8, 10, 5)
        head(2 if name in ("GOUKI", "DAN") else 3)
        if name == "RYU":
            rect(2, x - 13, y - 4, x + 9, y - 2)
            if 3 <= i <= 6:
                d.line([(0, 11), (w // 2, 4), (w - 1, 10)], 1, 7)
                oval(2, w - 5, 10, 4, 4)
            else:
                oval(2, x - 7, y + 10, 5, 5)
                oval(2, w - 5, y + 10, 5, 5)
        if name == "KEN":
            oval(2, x - 6, y + 10, 5, 5)
            oval(2, x + 4, y + 13, 5, 4)
            if i == 4:
                rect(2, 8, 0, 18, 6)
                oval(3, 11, 17, 10, 8)
            if i == 10:
                rect(0, 0, 0, 9, 10)
        if name == "DAN" and i <= 6:
            oval(0, x - 7, y + 10, 4, 4)
    elif name == "SAKURA":
        rect(1, 0, 0, w, h)
        if i == 1:
            rect(0, 0, h - 10, w, h)
            rect(3, 0, h - 4, w, h)
        else:
            oval(2, x - 5, y + 17, 10, 10)
            if i >= 3:
                rect(2, x - 16, h - 12, x + 4, h - 4)
            if i in (3, 4, 5, 6):
                oval(3, x + 6, y + 8, 4, 3)
        head(2)
        rect(1, x - 9, y - 5, x + 8, y - 4)
        oval(3, x - 1, y + 10, 3, 2)
    elif name == "CHUN-LI":
        rect(3, 0, 0, w, h)
        oval(1, x - 8 if i == 2 else x, y + 7, 10, 9)
        head(2)
        oval(3, x - 6, y - 6, 4, 4)
    elif name == "IBUKI":
        rect(1, 0, 0, w, h)
        rect(2, 0, 0, w, 14)
        oval(2, x, y, 9, 10)
        oval(0, x + 1, y, 6, 3)
        rect(2, 0, h - 5, w, h)
        if i == 1:
            rect(1, 0, 0, w, h)
            rect(2, 23, 0, w, 6)
            oval(2, x, y, 9, 5)
        if 2 <= i <= 8:
            rect(1, 0, 0, w, h)
            oval(2, x, y - 2, 11, 12)
            oval(0, x, y + 2, 6, 6)
            rect(3, x - 8, 26, x + 6, 29)
            if i == 8:
                rect(3, 41, 10, w, 21)
    elif name == "LEI-LEI":
        rect(1, 0, 0, w, h)
        oval(2, x - 3, y, 11, 9)
        oval(0, x + 1, y, 5, 5)
        rect(1, 0, 0, w, y - 6)
        rect(3, x, y - 6, x + 2, y)
        if i <= 5:
            oval(2, x + 4, y + 11, 9, 6)
            rect(3, x - 3, y + 16, w, h)
        else:
            rect(3, 0, 21, 11, h)
            rect(2, x + 6, 13, w, 21)
    elif name == "TABASA":
        rect(2, 0, 0, w, h)
        if i in (7, 10):
            rect(1, w - 17, 0, w, h)
        if i <= 5:
            oval(3, w - 9, h - 8, 8, 8)
            rect(1, x + 8, y - 14, w, y - 11)
        if i == 11:
            oval(3, w - 7, h - 14, 6, 6)
        oval(0, x, y, 5, 4)
        oval(1, x - 3, y + 6, 6, 3)
        oval(3, x - 2, y + 10, 5, 2)
    elif name == "ZANGIEF":
        oval(1, 27, 26, 8, 5)
        rect(1, 20, h - 10, w, h)
        oval(2, 8, 13, 4, 4)
    return np.asarray(im)


def paint(
    name: str, i: int, data: bytes, mirrored: bool
) -> Iterator[tuple[bytes, bytes]]:
    rows = list(TILE.iter_unpack(data))
    canvas = np.zeros((264, 264), "u1")
    for x, y, f, raw, _ in rows:
        canvas[y : y + 8, x : x + 8] |= flip(decode(raw), f)
    yy, xx = np.where(canvas)
    x0, y0 = int(min(xx)), int(min(yy))
    w, h = int(max(xx)) - x0 + 1, int(max(yy)) - y0 + 1
    canvas.fill(0)
    m = mask(name, i, w, h)
    canvas[y0 : y0 + h, x0 : x0 + w] = m[:, ::-1] if mirrored else m
    for x, y, f, raw, _ in rows:
        src = decode(raw)
        if eligible(src):
            group = flip(canvas[y : y + 8, x : x + 8], f)
            yield raw, encode(np.where(src, src + 4 * group, 0))


def ranked(group: dict, space: int) -> list:
    # Prioritize drawings below 10% accent coverage, then recovered area.
    if space < 0:
        raise ValueError("overfull bank")
    return sorted(group, key=lambda r: (group[r][:2], r), reverse=True)[:space]


def select(
    rom: bytes, votes: dict, priority: dict, *, target_base: int = CLASS_TABLE_BASE
) -> list:
    protected = {raw for raw, _ in catalogue(rom)}
    groups = [{} for _ in range(16)]
    for raw, counts in votes.items():
        if raw in protected:
            continue
        tile = consensus(counts)
        ink = sum(
            b.bit_count() for b in (a | b for a, b in zip(tile[2::4], tile[3::4]))
        )
        if ink:
            groups[hash16(raw) >> 12][raw] = (priority[raw], ink, tile)
    choices = []
    for k, group in enumerate(groups):
        start = ((16 + k) << 16) + CLASS_TABLE_BASE
        used = HEADER.unpack_from(rom, start)[1]
        space = (65536 - target_base - 70) // CONTEXT_RECORD.size - used
        ordered = ranked(group, space)
        if len(group) > space:
            print("shard", k, "deferred", len(group) - space)
        choices.append({raw: {group[raw][2]} for raw in ordered})
    return choices


def observations(dense: Path, contact: Path) -> tuple:
    owners = defaultdict(set)
    seen = defaultdict(set)
    votes = defaultdict(Counter)
    priority = Counter()
    digest = sha256()
    for root in (dense, contact):
        for side in ("player", "opponent"):
            for folder in sorted((root / side).glob("*")):
                name = folder.name.split("__")[-1]
                checked = set()
                for rec in csv.DictReader(
                    (folder / "samples.csv").read_text().splitlines()
                ):
                    key = rec["pose"]
                    if not key or key in checked:
                        continue
                    checked.add(key)
                    data = (folder / (key + ".bin")).read_bytes()
                    if sha256(data).hexdigest() != key:
                        raise ValueError("capture digest")
                    for _, _, _, raw, _ in TILE.iter_unpack(data):
                        owners[raw].add(name)
                    accent = int(rec["accent"])
                    visible = int(rec["visible"])
                    if (
                        key in seen[name]
                        or accent * (10 if name == "ZANGIEF" else 4) >= visible
                    ):
                        continue
                    seen[name].add(key)
                    i = len(seen[name])
                    digest.update((side + name + key).encode())
                    if name == "KEN" and i == 11:
                        continue  # torn transfer
                    for raw, out in paint(name, i, data, side == "opponent"):
                        votes[raw][out] += 1
                        priority[raw] = max(priority[raw], int(accent * 10 < visible))
    if (
        digest.hexdigest()
        != "a60d24482a6d07e02bda204f52ed9bd6edb997ce725aff57731319dc20a2e601"
    ):
        raise ValueError("unexpected observation order")
    proposals = {r: v for r, v in votes.items() if len(owners[r]) == 1}
    shared = shared_gi(dense, contact, owners)
    proposals.update(shared)
    return proposals, priority, shared


def build(rom: bytes, dense: Path, contact: Path) -> bytes:
    if sha256(rom).hexdigest() != T102:
        raise ValueError("expected T102")
    proposals, priority, shared = observations(dense, contact)
    choices = select(rom, proposals, priority)
    print("shared gi", sum(raw in shared for bucket in choices for raw in bucket))
    result = install(rom, bytearray(rom), choices)
    if (
        sha256(result).hexdigest()
        != "49e4a5addeeaa7cf0a58a0f1d8d6d7cd6806146741c0fbaefe8497208fcf6634"
    ):
        raise ValueError("unexpected T103 result")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("t102", "dense", "contact", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    args.output.write_bytes(build(args.t102.read_bytes(), args.dense, args.contact))
