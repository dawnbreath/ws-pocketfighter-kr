"""Apply T102 material masks to the T101 catalogue, preserving existing rows."""

from collections.abc import Iterator
import csv, argparse
from asm import assemble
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

RC = "03d5c40b525f6734a99485bc69035167520fdeb90cc1eb10f439f191a7812d24"
# Head centres in right-facing opaque bounds. Order pinned by the capture digest.
HEADS = {
    "RYU": [
        (16, 9),
        (16, 8),
        (16, 9),
        (17, 9),
        (19, 10),
        (16, 8),
        (20, 10),
        (16, 11),
        (27, 10),
        (22, 12),
        (18, 10),
        (18, 11),
        (16, 19),
        (10, 17),
        (10, 20),
        (15, 10),
        (21, 18),
        (20, 15),
        (18, 12),
        (14, 10),
        (17, 10),
        (16, 10),
    ],
    "GOUKI": [
        (12, 9),
        (14, 10),
        (15, 9),
        (14, 9),
        (18, 10),
        (12, 10),
        (11, 10),
        (13, 9),
        (23, 11),
        (17, 11),
        (19, 12),
        (15, 18),
        (11, 17),
        (10, 19),
        (15, 11),
        (32, 11),
        (30, 11),
        (29, 12),
    ],
    "KEN": [
        (17, 10),
        (13, 9),
        (11, 9),
        (13, 9),
        (12, 14),
        (10, 13),
        (12, 10),
        (15, 9),
        (15, 10),
        (14, 24),
        (16, 29),
        (9, 17),
        (11, 12),
        (28, 12),
        (15, 19),
        (11, 18),
        (16, 9),
        (22, 13),
        (21, 17),
        (22, 13),
        (17, 11),
        (11, 9),
        (16, 10),
        (23, 28),
        (19, 37),
        (10, 32),
        (23, 18),
        (20, 10),
        (11, 10),
        (6, 20),
        (18, 38),
    ],
    "DAN": [
        (20, 12),
        (23, 9),
        (32, 16),
        (22, 15),
        (17, 10),
        (24, 9),
        (25, 9),
        (23, 10),
        (18, 10),
        (17, 17),
        (11, 22),
        (10, 24),
        (10, 20),
        (16, 14),
        (29, 11),
        (10, 11),
        (11, 9),
    ],
    "CHUN-LI": [
        (12, 8),
        (12, 10),
        (10, 9),
        (19, 12),
        (22, 11),
        (14, 8),
        (17, 10),
        (23, 12),
        (16, 13),
        (12, 35),
        (23, 13),
        (23, 13),
        (32, 11),
        (22, 11),
        (12, 10),
        (25, 10),
        (29, 27),
        (12, 34),
    ],
    "SAKURA": [
        (24, 12),
        (19, 10),
        (10, 10),
        (26, 11),
        (33, 10),
        (29, 11),
        (25, 9),
        (24, 10),
        (25, 13),
        (30, 12),
        (24, 11),
        (30, 16),
        (23, 20),
        (12, 27),
        (13, 29),
        (27, 24),
        (28, 10),
        (30, 12),
        (27, 22),
        (26, 20),
        (29, 22),
        (29, 22),
    ],
    "MORRIGAN": [
        (14, 16),
        (20, 13),
        (26, 12),
        (30, 12),
        (16, 10),
        (17, 11),
        (11, 19),
        (23, 13),
        (25, 12),
    ],
    "FELICIA": [
        (15, 5),
        (17, 20),
        (13, 16),
        (16, 16),
        (18, 18),
        (20, 14),
        (26, 15),
        (16, 5),
        (13, 27),
        (14, 15),
        (18, 19),
        (19, 16),
        (17, 17),
        (21, 22),
        (34, 16),
        (36, 15),
        (31, 16),
        (19, 25),
    ],
    "IBUKI": [
        (19, 10),
        (22, 12),
        (13, 9),
        (11, 9),
        (30, 10),
        (18, 12),
        (44, 19),
        (39, 14),
        (21, 14),
        (20, 12),
        (21, 11),
        (41, 10),
        (43, 10),
        (10, 22),
        (14, 29),
        (12, 16),
        (10, 27),
        (10, 18),
    ],
    "LEI-LEI": [
        (29, 18),
        (34, 18),
        (24, 41),
        (20, 29),
        (17, 17),
        (19, 18),
        (45, 17),
        (19, 17),
        (17, 18),
        (15, 23),
        (18, 17),
        (23, 18),
    ],
    "TABASA": [
        (30, 22),
        (26, 22),
        (27, 22),
        (29, 24),
        (31, 28),
        (16, 19),
        (36, 28),
        (23, 22),
        (23, 22),
        (24, 24),
        (22, 27),
        (21, 27),
    ],
    "ZANGIEF": [
        (25, 7),
        (24, 9),
        (26, 8),
        (28, 8),
        (30, 9),
        (22, 9),
        (24, 9),
        (25, 6),
        (20, 8),
        (18, 9),
    ],
}

EXTRA = {
    "SAKURA": [(20, 19), (16, 18), (17, 19)],
    "IBUKI": [(15, 9)],
    "TABASA": [(27, 17)],
    "GOUKI": [(13, 12)],
}


def mask(name: str, i: int, w: int, h: int) -> np.ndarray:
    im = Image.new("L", (w, h))
    d = ImageDraw.Draw(im)
    x, y = HEADS[name][i - 1] if i > 0 else EXTRA[name][-i - 1]

    def box(g, a, b, c, e):
        if c >= a and e >= b:
            d.rectangle((a, b, c, e), g)

    def oval(g, a, b, r, s):
        d.ellipse((a - r, b - s, a + r, b + s), g)

    def head(g):
        oval(g, x, y - 2, 11, 10)
        oval(0, x + 2, y + 3, 7, 6)

    if name in ("RYU", "KEN", "GOUKI", "DAN"):
        box(1, 0, 0, w, h - 6)
        if name == "KEN" and i in (24, 25, 26, 27, 31):
            box(1, 0, 0, w, h)
            box(0, 0, 0, w, 5)
            oval(3, x, y + 2, 11, 9)
            oval(0, x + 2, y - 3, 6, 5)
        else:
            if name == "DAN":
                box(2, 0, 0, x - 5, y + 4)
            if name == "GOUKI":
                oval(3, x, y + 9, 12, 5)
            head(3 if name in ("RYU", "KEN") else 2)
            if name == "RYU":
                box(2, 0, y - 3, x + 10, y - 1)
            if name != "GOUKI":
                oval(2, x + 10, y + 10, 5, 5)
            if name == "KEN" and i in (2, 3, 4, 5, 6, 7, 10, 11):
                box(0, w - 8, 0, w, h)
            if name == "KEN" and i in (2, 3, 4, 15):
                oval(3, x - 1, y - 1, 9, 8)
    elif name == "CHUN-LI":
        box(3, 0, 0, w, h)
        oval(1, x - 3, y + 11, 12, 10)
        if i in (10, 17, 18):
            oval(1, x, y - 11, 10, 9)
        head(2)
        oval(3, x - 6, y - 5, 4, 4)
        if i in (6, 7, 8):
            oval(1, w - 10, y + 4, 11, 12)
            if i == 7:
                oval(1, 7, y + 4, 8, 10)
        if i == 4:
            box(0, w - 16, 0, w, h)
    elif name == "SAKURA":
        box(2, 0, 0, w, y + 2)
        oval(1, x - 2, y + 12, 12, 8)
        oval(2, x - 3, y + 20, 10, 4)
        head(2)
        box(1, x - 11, y - 5, x + 10, y - 4)
        oval(3, x + 1, y + 10, 4, 3)
        oval(3, x + 12, y + 7, 4, 5)
        box(3, 0, h - 4, w, h)
        if i < 0:
            box(1, 0, 0, w, y - 9)
            box(2, 0, y + 12, w, h)
            oval(3, x, y + 10, 3, 2)
    elif name == "MORRIGAN":
        box(1, 0, 0, w, y + 6)
        box(2, 0, y + 7, w, y + 14)
        box(3, 0, y + 15, w, h)
        head(1)
        if i <= 4:
            d.line((0, 9, w - 1, h - 1), 2, 3)
        if i >= 8:
            box(2, 26, 27, w, h)
    elif name == "FELICIA":
        box(1, 0, 0, w, h)
        box(2, 0, 0, x + 9, y)
        oval(2, x - 8, y, 9, 14)
        if i in (3, 4):
            oval(2, x + 8, y - 4, 11, 8)
        oval(0, x + 1, y + 2, 6, 6)
        if i not in (1, 8):
            oval(0, x + 2, y + 10, 5, 3)
    elif name == "IBUKI":
        box(1, 0, 0, w, h)
        box(2, 0, 0, x + 9, y)
        if i >= 14:
            box(1, 0, 0, w, y - 8)
        oval(2, x, y, 9, 9)
        oval(0, x + 2, y, 6, 3)
        box(2, x - 6, y + 3, x + 8, y + 7)
        box(2, 0, h - 5, w, h)
        if i in (12, 13):
            box(3, x + 9, y + 2, w, y + 9)
    elif name == "LEI-LEI":
        box(1, 0, 0, w, h)
        oval(2, x - 3, y, 13, 11)
        oval(0, x + 1, y + 1, 5, 5)
        box(1, x - 13, y - 17, x + 11, y - 6)
        box(3, x, y - 5, x + 2, y)
        box(3, 0, h - 6, w, h)
        if i in (2, 3, 4, 5, 12):
            box(3, x + 13, 0, w, h)
        if i in (6, 11):
            box(3, 0, 18, 17, h)
    elif name == "TABASA":
        box(2, 0, 0, w, h)
        box(3, 0, y - 5, w, y - 4)
        oval(0, x, y + 2, 5, 4)
        oval(1, x - 1, y + 9, 7, 4)
        oval(3, x - 2, y + 14, 7, 2)
        if i in (1, 2, 4, 5, 7, 10, 12):
            box(1, w - 12, y + 8, w, h)
    elif name == "ZANGIEF":
        oval(1, [15, 12, 19, 23, 23, 20, 20, 17, 10, 15][i - 1], h - 16, 10, 5)
        box(1, 0, h - 6, w, h)
        if i in (6, 8, 9):
            box(2, w - 13, 9, w - 10, 21)
        if i == 8:
            box(0, 30, 0, w - 14, h)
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


def finish(
    rom: bytes, players: Path, opponents: Path, controls: Path | None = None
) -> bytes:
    second = controls is not None
    first = "21b9ee594bc7c1620cc0399f982764fd891cd58ce692e914c15bbaa553059213"
    if sha256(rom).hexdigest() != (first if second else RC):
        raise ValueError("expected T101")
    seen = defaultdict(set)
    owners = defaultdict(set)
    votes = defaultdict(Counter)
    digest = sha256()
    for root in ([controls / "player", controls / "opponent"] if second else []) + [
        players,
        opponents,
    ]:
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
                for raw, out in paint(
                    name,
                    (-1 if second else 1) * len(seen[name]),
                    data,
                    "__" in folder.name,
                ):
                    votes[raw][out] += 1
    if (
        second
        and digest.hexdigest()
        != "9ad5068669d0a91e1b16650eb5d674308da4042aa2d584916b10bb7c1863fa37"
    ):
        raise ValueError("intermediate drawing set changed")
    if (
        not second
        and digest.hexdigest()
        != "f6cfe42b2179352bc31ead311cd1f521183396f368af36221a0d8dbdfa0ad1dd"
    ):
        raise ValueError("T101 drawing set changed")
    choices = [defaultdict(set) for _ in range(16)]
    for raw, count in votes.items():
        if len(owners[raw]) == 1:
            choices[hash16(raw) >> 12][raw].add(consensus(count))
    result = bytearray(rom)
    if second:
        flags = dict.fromkeys(
            "STAGE_BG PREFIX_INDEX CONTEXT SHARDED FULLTILE BPP4 HYBRID CTAB FPAL CARD_RAMPS".split(),
            "1",
        )
        old, _ = assemble("col", flags)
        new, _ = assemble("col", dict(flags, CARD_DETAIL="1"))
        if not len(old) < len(new) < 0x800:
            raise ValueError("hook size")
        for k in (13, *range(16, 32)):
            start = k << 16
            if rom[start : start + len(new)] != old.ljust(len(new), b"\xff"):
                raise ValueError("hook mismatch")
            result[start : start + len(new)] = new
    result = install(rom, result, choices)
    if sha256(result).hexdigest() != (
        "76ebe6e1104256d61110cabc350ec6efe6a6930a6284cd9524150aa8f0fbde84"
        if second
        else first
    ):
        raise ValueError("candidate digest mismatch")
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("candidate", "players", "opponents", "output"):
        p.add_argument(name, type=Path)
    p.add_argument("--controls", type=Path)
    a = p.parse_args()
    a.output.write_bytes(
        finish(a.candidate.read_bytes(), a.players, a.opponents, a.controls)
    )
