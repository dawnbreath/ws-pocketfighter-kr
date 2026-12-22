"""Remaining T101 material masks in right-facing coordinates."""

import csv, argparse
from collections import defaultdict, Counter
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
)

RC = "ce8be79b48a42c75b3538b865bc0de915082fede15d316a1bba4cb6af25cfcf1"


def mask(name: str, i: int, w: int, h: int) -> np.ndarray:
    im = Image.new("L", (w, h))
    d = ImageDraw.Draw(im)

    def oval(g, x, y, rx, ry):
        d.ellipse((x - rx, y - ry, x + rx, y + ry), g)

    def box(g, x, y, r, b):
        d.rectangle((x, y, r, b), g)

    if name == "KEN":
        # Hair centre and face orientation, including the two reversed kicks.
        x, y = [
            (16, 8),
            (14, 8),
            (18, 9),
            (17, 8),
            (19, 9),
            (20, 8),
            (19, 8),
            (17, 8),
            (20, 8),
            (17, 20),
            (12, 26),
            (8, 17),
            (11, 11),
            (20, 9),
            (15, 9),
            (12, 9),
            (13, 10),
            (30, 11),
            (13, 9),
            (11, 9),
            (12, 9),
            (9, 10),
            (20, 9),
            (15, 7),
            (23, 13),
            (21, 9),
            (13, 14),
            (13, 15),
            (20, 14),
            (16, 14),
            (27, 11),
            (12, 9),
        ][i - 1]
        box(1, 0, 0, w, h - 5)
        oval(3, x, y, 11, 10)
        oval(
            0,
            x + (-3 if i in [10, 11, 12, 18, 22, 24, 27, 28, 30, 31] else 2),
            y + 4,
            6,
            5,
        )
        if i in (4, 5, 6, 7, 8, 9):
            oval(2, w - 5, 16, 4, 5)
        if i in (1, 2, 3, 4, 5, 7, 8, 9, 13, 14, 15, 16, 19, 20, 21, 22, 23, 24, 32):
            oval(2, x - 8, y + 12, 4, 4)
            oval(0, x, y + 12, 3, 3)
        if i in (16, 17, 21, 24, 29, 30):
            oval(0, w - 5, 15, 5, 8)
        if i == 18:
            oval(0, 4, 19, 5, 8)
        if i in (25, 26, 27, 28):
            box(2, 0, 3, 7, 13)
    elif name == "ZANGIEF":
        x, y = [(22, 24), (27, 23), (27, 28), (21, 23), (20, 26), (23, 25)][i - 1]
        oval(1, x, y, 8, 5)
        if i in (1, 2, 3, 4, 5):
            box(2, 0, h - 6, w, h)
        if i in (2, 3, 5):
            oval(2, 6, 13, 4, 4)
        if i == 1:
            oval(2, 36, 15, 4, 4)
    elif name == "CHUN-LI":
        # Alternate outfit in the sword animation.
        x, y = [
            (24, 9),
            (20, 9),
            (17, 9),
            (17, 9),
            (11, 8),
            (13, 9),
            (15, 8),
            (18, 9),
            (20, 18),
        ][i - 1]
        oval(2, x, y, 10, 9)
        oval(0, x + 3, y + 3, 6, 5)
        oval(1, x - 2, y + 14, 9, 7)
        if i in (1, 2, 3, 4, 8, 9):
            oval(1, x - 2, y - 5, 10, 4)
            box(2, 8, y + 19, w - 6, h - 4)
            if i in (3, 4):
                box(3, 29, 11, w, 19)
            if i == 9:
                box(3, 30, 0, w, 14)
        else:
            oval(3, x + 7, y - 5, 4, 3)
            box(3, 0, h - 6, w, h)
            if i == 6:
                oval(3, w - 5, 15, 5, 6)
    elif name == "IBUKI":
        x, y = [
            (17, 9),
            (9, 9),
            (34, 33),
            (28, 16),
            (17, 15),
            (13, 37),
            (16, 10),
            (8, 10),
            (40, 22),
        ][i - 1]
        box(1, 0, 0, w, h)
        oval(2, x, y, 10, 10)
        oval(0, x + 2, y + 2, 6, 4)
        oval(3, x, y + 6, 6, 3)
        if i == 3:
            box(2, 28, 26, w, 32)
        if i in (1, 7, 8):
            box(2, 22, 0, w, h - 10)
        if i == 6:
            box(2, 0, 0, w, 31)
        if i == 9:
            box(2, 0, 0, w, 17)
        if i in (1, 5, 6, 7, 8):
            box(2, 0, h - 5, w, h)
    elif name == "MORRIGAN":
        box(1, 0, 0, w, 30)
        oval(0, 12, 15, 6, 5)
        oval(2, 11, 25, 6, 5)
        box(3, 5, 30, 16, h)
        oval(2, 5, 4, 3, 2)
        oval(2, 20, 4, 3, 2)
    else:
        raise ValueError(name)
    return np.asarray(im)


def paint(name, i, data):
    rows = list(TILE.iter_unpack(data))
    if name == "ZANGIEF" and i == 6:
        rows = [
            (x if x < 200 else x - 256, y, f, raw, out) for x, y, f, raw, out in rows
        ]
        left = min(r[0] for r in rows)
        rows = [(x - left, y, f, raw, out) for x, y, f, raw, out in rows]
    canvas = np.zeros((264, 264), "u1")
    for x, y, f, raw, _ in rows:
        canvas[y : y + 8, x : x + 8] |= flip(decode(raw), f)
    yy, xx = np.where(canvas)
    x0, y0 = int(min(xx)), int(min(yy))
    w, h = int(max(xx)) - x0 + 1, int(max(yy)) - y0 + 1
    canvas.fill(0)
    m = mask(name, i, w, h)
    canvas[y0 : y0 + h, x0 : x0 + w] = m if name == "MORRIGAN" else m[:, ::-1]
    for x, y, f, raw, _ in rows:
        src = decode(raw)
        if eligible(src):
            group = flip(canvas[y : y + 8, x : x + 8], f)
            yield raw, encode(np.where(src, src + 4 * group, 0))


def finish(rom: bytes, players: Path, opponents: Path) -> bytes:
    if sha256(rom).hexdigest() != RC:
        raise ValueError("expected T101 intermediate")
    seen = defaultdict(set)
    owners = defaultdict(set)
    votes = defaultdict(Counter)
    digest = sha256()
    for root in (players, opponents):
        for folder in sorted(p for p in root.iterdir() if p.is_dir()):
            name = folder.name.split("__")[-1]
            for rec in csv.DictReader(
                (folder / "samples.csv").read_text().splitlines()
            ):
                key = rec["pose"]
                if not key:
                    continue
                data = (folder / (key + ".bin")).read_bytes()
                if sha256(data).hexdigest() != key:
                    raise ValueError("capture mismatch")
                for _, _, _, raw, _ in TILE.iter_unpack(data):
                    owners[raw].add(name)
                if (
                    rec["mode"] == "intro"
                    or key in seen[name]
                    or int(rec["accent"]) * 10 >= int(rec["visible"])
                ):
                    continue
                seen[name].add(key)
                digest.update((name + key).encode())
                for raw, out in paint(name, len(seen[name]), data):
                    votes[raw][out] += 1
    if (
        digest.hexdigest()
        != "8c68387bf3e2887eddee72a980cc7fc6f36c4259a1656a9ace161955c27b5d1d"
    ):
        raise ValueError("opponent drawing set changed")
    choices = [defaultdict(set) for _ in range(16)]
    for raw, count in votes.items():
        if len(owners[raw]) == 1:
            choices[hash16(raw) >> 12][raw].add(consensus(count))
    result = install(rom, bytearray(rom), choices)
    if (
        sha256(result).hexdigest()
        != "03d5c40b525f6734a99485bc69035167520fdeb90cc1eb10f439f191a7812d24"
    ):
        raise ValueError("T101 digest mismatch")
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("candidate", "players", "opponents", "output"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    a.output.write_bytes(finish(a.candidate.read_bytes(), a.players, a.opponents))
