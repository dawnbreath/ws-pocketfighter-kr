"""Add actor materials to T100 observations in the T99 CTB4 catalogue."""

import argparse, csv, struct
from collections import defaultdict, Counter
from pathlib import Path
from hashlib import sha256
import numpy as np
from PIL import Image, ImageDraw
from rebuild_t99 import (
    decode,
    encode,
    flip,
    eligible,
    extend,
    CLASS_TABLE_BASE,
    CLASS_PREFIX_BASE,
    HEADER,
    CONTEXT_RECORD,
    context_prefix_index,
    hash16,
)

T99 = "4e26db3dec4b913fc33a6fa9eb27562ed1c3244e04826a2077eb2f8b616a8c7d"
TILE = struct.Struct("<BBB16s32s")


def materials(name: str, i: int, w: int, h: int) -> np.ndarray:
    # All coordinates start at the opaque bounding box. Material zero keeps
    # the original ramp. Never use the region itself as a transparency mask.
    im = Image.new("L", (w, h))
    d = ImageDraw.Draw(im)

    def box(g: int, x: int, y: int, r: int, b: int):
        d.rectangle((x, y, r, b), g)

    def oval(g: int, x: int, y: int, rx: int, ry: int):
        d.ellipse((x - rx, y - ry, x + rx, y + ry), g)

    def poly(g: int, *xy: int):
        d.polygon(xy, g)

    if i < 0:
        # Entrances have independent numbering. Preserve Gouki's silhouette.
        j = -i
        if name == "CHUN-LI":
            oval(2, 11, 7, 10, 9)
            oval(0, 13, 10, 6, 5)
            oval(3, 5, 5, 3, 4)
            oval(3, 19, 6, 3, 4)
            oval(1, 12, 21, 9, 8)
            box(3, 0, h - 4, w, h)
            if j in (2, 4, 5, 6, 7):
                box(3, 23, 14, w, 28)
        elif name == "DAN":
            if j <= 6:
                box(1, 0, 0, w, h)
                x, y = [(6, 7), (6, 7), (17, 8), (14, 19), (10, 8), (11, 6)][j - 1]
                oval(2, x, y, 8, 7)
                oval(0, x, y + 2, 5, 4)
            else:
                oval(2, 21, 8, 10, 9)
                oval(0, 22, 11, 6, 5)
                oval(1, 14, 21, 10, 8)
        elif name == "FELICIA":
            if j >= 4:
                return materials(name, {4: 2, 5: 1, 6: 3}[j], w, h)
            box(1, 0, 0, w, h)
            oval(2, 17, 12, 14, 13)
            oval(0, 21, 16, 5, 6)
            oval(1, 12, 6, 3, 4)
        elif name == "GOUKI" and j < 5:
            oval(2, 13, 8, 11, 9)
            oval(0, 15, 11, 6, 5)
            box(1, 3, 18, w - 5, h - 6)
            box(3, 5, 17, w - 6, 19)
        elif name == "IBUKI":
            oval(2, 19, 14, 11, 10)
            oval(0, 20, 16, 6, 4)
            oval(3, 19, 20, 7, 3)
            box(1, 10, 24, 29, 42)
        elif name in ("RYU", "KEN"):
            x = 14 if name == "KEN" else w // 2
            oval(3, x, 7, 10, 9)
            oval(0, x + 1, 11, 6, 6)
            poly(
                1,
                x - 8,
                17,
                x + 6,
                17,
                x + 6,
                26,
                x + 10,
                35,
                x + 2,
                35,
                x,
                32,
                x - 8,
                36,
                x - 11,
                32,
            )
            oval(0, x, 19, 3, 3)
            if name == "RYU":
                box(2, x - 10, 5, x + 8, 7)
                oval(2, x - 7, 20, 4, 4)
                oval(2, x + 6, 19, 3, 3)
                box(3, x - 6, 26, x + 5, 27)
            else:
                oval(2, x - 8, 21, 4, 4)
                oval(2, w - 5, 17, 4, 3)
        elif name == "SAKURA":
            x = [11, 10, 10, 12, 12, 12, 25, 25, 25, 25][j - 1]
            oval(2, x, 11, 11, 10)
            oval(0, x - 2, 14, 6, 5)
            box(1, x - 10, 6, x + 8, 7)
            oval(1, x, 23, 8, 6)
            oval(3, x - 3, 23, 2, 3)
            oval(2, x + 3, 30, 8, 4)
            box(3, 0, h - 4, w, h)
        elif name == "TABASA":
            if j < 6:
                oval(3, w - 9, 23, 8, 8)
                if j > 1:
                    oval(2, w - 29, 8, 13, 11)
                    oval(1, w - 29, 32, 6, 9)
            else:
                poly(2, 2, 0, 34, 0, 42, 28, 0, 28)
                box(1, 14, 34, 30, 45)
        elif name == "ZANGIEF":
            if j == 1:
                box(1, 3, 0, 19, 28)
            else:
                oval(1, 26, 28, 8, 5)
            box(2, 4, h - 6, w, h)
        return np.asarray(im)
    if name == "FELICIA":
        # White paws and ears, cobalt mane. The narrow jump effect has a separate mask.
        if i in (1, 2, 3):
            box(1, 0, 0, w, 38)
            oval(2, 15, 13, 12, 14)
            poly(2, 5, 6, 12, 3, 14, 21, 9, 29, 6, 24)
            oval(1, 9, 6, 3, 4)
            oval(0, 18, 14, 5, 6)
            poly(
                0, 11, 20, 19, 19, 22, 24, 19, 27, 22, 31, 18, 30, 14, 27, 10, 31, 9, 26
            )
            oval(1, 7, 22, 4, 3)
        elif i == 7:
            # The jump spin is a streak of fur.
            box(1, 0, 0, w, h)
            poly(2, 0, 0, w, 0, 0, h)
        elif i in (4, 5, 6, 8, 9, 10, 11):
            cx, cy = {
                4: (29, 16),
                5: (26, 15),
                6: (22, 16),
                8: (17, 11),
                9: (15, 18),
                10: (23, 18),
                11: (21, 13),
            }[i]
            box(1, 0, 0, w, h)
            oval(2, cx - 5, cy - 2, 16, 14)
            oval(0, cx, cy, 5, 6)
            oval(0, cx, cy + 10, 6, 5)
            oval(1, cx - 8, cy - 10, 3, 4)
            if i in (4, 5, 10):
                oval(2, cx - 13, cy - 6, 10, 8)
    elif name in ("DAN", "RYU", "KEN", "GOUKI"):
        hair = {"DAN": 2, "RYU": 3, "KEN": 3, "GOUKI": 2}[name]
        # Centre of the head and height of the gi for each upright action.
        heads = {
            "DAN": [
                (15, 8),
                (13, 8),
                (12, 8),
                (15, 8),
                (16, 8),
                (23, 9),
                (20, 9),
                (37, 9),
                (23, 30),
                (10, 10),
                (25, 25),
                (16, 12),
                (12, 16),
            ],
            "RYU": [
                (15, 8),
                (13, 8),
                (13, 8),
                (14, 8),
                (13, 8),
                (13, 8),
                (13, 8),
                (15, 8),
                (16, 8),
                (16, 16),
                (13, 17),
                (10, 10),
                (13, 10),
                (33, 17),
                (27, 11),
                (27, 11),
                (27, 11),
                (26, 11),
            ],
            "KEN": [
                (15, 8),
                (13, 8),
                (13, 8),
                (16, 8),
                (15, 8),
                (13, 11),
                (15, 9),
                (16, 8),
                (15, 8),
                (18, 12),
                (14, 8),
            ],
            "GOUKI": [
                (14, 10),
                (14, 10),
                (17, 10),
                (14, 10),
                (14, 10),
                (16, 12),
                (30, 13),
                (18, 26),
                (30, 10),
                (22, 12),
                (9, 11),
                (10, 9),
                (30, 10),
                (10, 9),
                (10, 9),
                (14, 11),
            ],
        }
        x, y = heads[name][i - 1]
        if (
            (name == "DAN" and i >= 8)
            or (name == "GOUKI" and i >= 7)
            or (name == "RYU" and i >= 15)
        ):
            box(1, 0, 0, w, h)
            oval(hair, x, y, 10, 10)
            oval(0, x, y + 2, 6, 6)
            if name == "RYU":
                box(2, x - 10, y - 3, x + 8, y - 1)
                oval(2, 12, 13, 4, 4)
            if name == "DAN" and i == 8:
                box(0, 46, 0, w, h)
        else:
            oval(hair, x, y - 2, 10, 9)
            oval(0, x + 2, y + 3, 6, 6)
            if name == "RYU":
                poly(
                    2,
                    x - 10,
                    y - 2,
                    x + 9,
                    y - 3,
                    x + 9,
                    y - 1,
                    x - 8,
                    y,
                    x - 12,
                    y + 5,
                )
            if name == "DAN":
                oval(2, x - 8, y + 1, 3, 5)
            waist = y + 19
            poly(
                1,
                x - 8,
                y + 8,
                x + 5,
                y + 10,
                x + 8,
                y + 15,
                w - 1,
                h - 5,
                w - 8,
                h - 3,
                x - 1,
                h - 9,
                7,
                h - 3,
                0,
                h - 6,
                x - 10,
                waist,
            )
            oval(0, x + 1, y + 12, 3, 3)
            if name in ("KEN", "RYU", "DAN"):
                glove = 2 if name != "DAN" else 0
                oval(glove, x - 9, y + 13, 4, 4)
                oval(glove, x + 7, y + 12, 3, 4)
            if name == "RYU":
                box(3, x - 7, waist - 1, x + 5, waist)
            if name == "GOUKI":
                box(3, x - 7, y + 8, x + 6, y + 10)
            if (name == "RYU" and i in (12, 13, 14)) or (
                name == "KEN" and i in (6, 11)
            ):
                box(1, x + 4, y + 16, w - 8, h - 5)
                box(0, w - 7, y + 12, w, h)
            if name == "GOUKI" and i == 4:
                box(0, 24, 0, w, h)
    elif name == "LEI-LEI":
        # Hat, dark robe and light cuffs. Keep detached props on their own ramp.
        x, y = [
            (14, 14),
            (13, 14),
            (14, 16),
            (14, 16),
            (16, 17),
            (22, 14),
            (19, 13),
            (23, 15),
            (20, 14),
            (14, 13),
            (14, 13),
            (14, 13),
            (19, 18),
            (26, 18),
            (18, 14),
        ][i - 1]
        oval(2, x, y + 4, 12, 11)
        box(2, 0, y + 5, w, h)
        oval(0, x + 2, y + 2, 5, 6)
        oval(1, x, y - 6, 11, 5)
        box(1, x - 12, y - 5, x + 12, y - 3)
        oval(3, x + 1, y - 6, 1, 1)
        if i in (10, 11, 12):
            box(0, 30, 0, w, h)
        if i in (1, 2, 3, 4, 6, 7, 8, 13, 14, 15):
            oval(3, 5, h - 7, 6, 6)
            oval(3, w - 6, h - 7, 6, 6)
        if i in (6, 7, 8):
            oval(3, 6, 23, 6, 6)
    elif name == "CHUN-LI":
        x, y = [(13, 8), (11, 8), (21, 12)][i - 1]
        oval(2, x, y, 10, 9)
        oval(0, x + 2, y + 3, 6, 6)
        oval(3, x - 6, y - 3, 3, 4)
        oval(3, x + 7, y - 4, 3, 3)
        oval(1, x, y + 15, 9, 8)
        if i == 3:
            box(1, 13, 19, 25, 24)
    elif name == "IBUKI":
        x, y = [(39, 10), (25, 15), (43, 11), (42, 13)][i - 1]
        oval(2, x, y, 11, 10)
        oval(0, x + 2, y + 1, 6, 5)
        box(3, x - 7, y + 4, x + 7, y + 8)
        oval(1, x, y + 15, 12, 8)
        if i > 2:
            box(2, 0, 5, x - 10, 13)
    elif name == "SAKURA":
        x, y = [
            (21, 8),
            (20, 8),
            (20, 8),
            (21, 8),
            (20, 9),
            (22, 9),
            (19, 9),
            (14, 8),
            (14, 8),
            (30, 12),
            (11, 9),
        ][i - 1]
        oval(2, x, y, 10, 9)
        oval(0, x + 1, y + 3, 6, 6)
        box(1, x - 10, y - 5, x + 9, y - 4)
        oval(1, x, y + 13, 8, 5)
        oval(3, x + 1, y + 12, 2, 3)
        oval(2, x, y + 20, 9, 4)
        oval(3, x - 9, y + 12, 3, 3)
        oval(3, x + 8, y + 13, 3, 3)
        if i <= 5:
            box(3, 0, h - 4, w, h)
    elif name == "MORRIGAN":
        if i not in (3, 4, 7):
            x, y = {1: (16, 10), 2: (24, 12), 5: (21, 22), 6: (14, 17)}[i]
            oval(1, x, y, 12, 11)
            oval(0, x + 1, y + 3, 6, 6)
            oval(2, x, y + 15, 7, 6)
            box(3, 0, y + 21, w, h)
            oval(2, x - 10, y - 5, 4, 4)
        else:
            oval(2, w // 2, 12, 12, 10)
            box(3, 0, 16, w, h)
    elif name == "TABASA":
        if i in (11, 12):
            box(2, 0, 0, 43, h)
            box(1, 12, 28, 29, 42)
            oval(0, 21, 13, 7, 5)
            oval(3, 10, 22, 8, 7)
            oval(3, 33, 22, 8, 7)
        elif i == 13:
            oval(2, 21, 21, 15, 16)
            oval(1, 21, 15, 7, 7)
        else:
            x, y = [
                (24, 31),
                (23, 31),
                (24, 31),
                (22, 31),
                (23, 31),
                (23, 31),
                (24, 23),
                (36, 27),
                (22, 27),
                (28, 28),
                (0, 0),
                (0, 0),
                (0, 0),
                (14, 19),
                (12, 19),
                (20, 25),
            ][i - 1]
            poly(2, 0, 0, w, 0, w, y - 4, x + 9, y - 3, x - 7, y - 2, x - 9, h, 0, h)
            oval(2, x, y - 5, 16, 3)
            box(1, x - 6, y + 6, x + 5, h - 5)
            oval(3, x - 4, y - 8, 2, 2)
            if i in (14, 15):
                box(1, x + 6, y + 6, w - 8, y + 13)
    elif name == "ZANGIEF":
        x, y = [(18, 23), (17, 26), (34, 21), (15, 21)][i - 1]
        oval(1, x, y, 7, 4)
        if i == 3:
            oval(2, 35, 28, 7, 5)
        if i < 3:
            box(2, 0, h - 6, w, h)
            oval(2, x - 10, y - 7, 3, 3)
    return np.asarray(im)


def regions(blob: bytes, name: str, i: int):
    rows = list(TILE.iter_unpack(blob))
    if name == "TABASA" and i < 0:
        # The entrance scrolls in from the left, wrapping negative OAM X.
        rows = [
            (x if x < 224 else x - 256, y, f, raw, out) for x, y, f, raw, out in rows
        ]
        left = min(row[0] for row in rows)
        rows = [(x - left, y, f, raw, out) for x, y, f, raw, out in rows]
    canvas = np.zeros((264, 264), "u1")
    for x, y, f, raw, _ in rows:
        canvas[y : y + 8, x : x + 8] |= flip(decode(raw), f)
    yy, xx = np.where(canvas)
    x0, y0 = int(min(xx)), int(min(yy))
    w, h = int(max(xx)) - x0 + 1, int(max(yy)) - y0 + 1
    canvas.fill(0)
    canvas[y0 : y0 + h, x0 : x0 + w] = materials(name, i, w, h)
    for x, y, f, raw, _ in rows:
        src = decode(raw)
        if eligible(src):
            group = flip(canvas[y : y + 8, x : x + 8], f)
            yield raw, encode(np.where(src, src + group * 4, 0))


def consensus(counts: Counter) -> bytes:
    # Each opaque pixel votes independently. Prefer the lower index on ties.
    if len(counts) == 1:
        return next(iter(counts))
    votes = np.zeros((16, 64), int)
    for tile, weight in counts.items():
        pix = np.unpackbits(
            np.frombuffer(tile, "u1").reshape(8, 4, 1), axis=2
        ).transpose(0, 2, 1) @ [1, 2, 4, 8]
        votes[pix.ravel(), np.arange(64)] += weight
    base = votes.argmax(0)
    return encode(base.reshape(8, 8))


def proposals(root: Path):
    owners = defaultdict(set)
    votes = defaultdict(Counter)
    digest = sha256()
    for actor in sorted(p for p in root.iterdir() if p.is_dir()):
        seen = {False: set(), True: set()}
        for rec in csv.DictReader((actor / "samples.csv").read_text().splitlines()):
            key = rec["pose"]
            if not key:
                continue
            data = (actor / (key + ".bin")).read_bytes()
            if sha256(data).hexdigest() != key:
                raise ValueError("capture digest")
            for _, _, _, src, _ in TILE.iter_unpack(data):
                owners[src].add(actor.name)
            intro = rec["mode"] == "intro"
            if key in seen[intro] or int(rec["accent"]) * 10 >= int(rec["visible"]):
                continue
            seen[intro].add(key)
            digest.update((actor.name + key).encode())
            for raw, output in regions(
                data, actor.name, (-1 if intro else 1) * len(seen[intro])
            ):
                votes[raw][output] += 1
    if (
        digest.hexdigest()
        != "62d22c07aeee4793099537d4a7538647f0b1c63e2a3245917cb01a7baf79ce56"
    ):
        raise ValueError("T100 drawing list or ordering changed")
    choices = [defaultdict(set) for _ in range(16)]
    for raw, counts in votes.items():
        if len(owners[raw]) != 1:
            continue
        choices[hash16(raw) >> 12][raw].add(consensus(counts))
    return choices


def build(rom: bytes, frames: Path) -> bytes:
    if sha256(rom).hexdigest() != T99:
        raise ValueError("expected T99")
    choices = proposals(frames)
    result = bytearray(rom)
    from asm import assemble

    flags = dict.fromkeys(
        "STAGE_BG PREFIX_INDEX CONTEXT SHARDED FULLTILE BPP4 HYBRID CTAB FPAL".split(),
        "1",
    )
    old, _ = assemble("col", flags)
    new, _ = assemble("col", dict(flags, CARD_RAMPS="1"))
    if not len(old) < len(new) < 0x800:
        raise ValueError("VBlank bank bounds")
    for k in (13, *range(16, 32)):
        base = k << 16
        if rom[base : base + len(new)] != old.ljust(len(new), b"\xff"):
            raise ValueError("unexpected colour hook")
        result[base : base + len(new)] = new
    result = install(rom, result, choices)
    if (
        sha256(result).hexdigest()
        != "ce8be79b48a42c75b3538b865bc0de915082fede15d316a1bba4cb6af25cfcf1"
    ):
        raise ValueError("unexpected candidate digest")
    return result


def install(rom: bytes, result: bytearray, choices: list) -> bytes:
    added = 0
    for k, group in enumerate(choices):
        bank = (16 + k) << 16
        start = bank + CLASS_TABLE_BASE
        size = 70 + HEADER.unpack_from(rom, start)[1] * CONTEXT_RECORD.size
        blob = rom[start : start + size]
        data = extend(blob, group)
        added += (len(data) - size) // CONTEXT_RECORD.size
        index = context_prefix_index(data)
        for base in ([bank, 0xD0000] if k == 0 else [bank]):
            ptr = base + CLASS_TABLE_BASE
            if rom[ptr : ptr + len(data)] != blob.ljust(len(data), b"\xff"):
                raise ValueError("occupied bank")
            result[ptr : ptr + len(data)] = data
            ptr = base + CLASS_PREFIX_BASE
            result[ptr : ptr + len(index)] = index
    struct.pack_into("<H", result, len(result) - 2, sum(result[:-2]) & 65535)
    print(added, "new records", sha256(result).hexdigest())
    return bytes(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("t99", "frames", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    args.output.write_bytes(build(args.t99.read_bytes(), args.frames))
