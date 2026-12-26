"""Colour the small portraits of the select screen for src/opening.asm.

Input is a private capture of the screen: ram (64 KiB) with Ryu chosen, shades
(states of FD00-FD23), and hidden: name -> the twelve tiles of Gouki and Dan,
which are sprites. Materials come from data/palettes/t114.txt.
"""

from pathlib import Path
import struct

import numpy as np

from class_table import hash16
from ending_colours import LEVELS, colour_distance, load, paint
from opening_colours import FADE, OWN, PROBES, levels, pixels, planar, ramp, rgb, to_rgb

SPEC = Path(__file__).parents[1] / "data/palettes/t114.txt"
PLACES = {  # map row and column
    "RYU": (4, 16), "KEN": (4, 19), "CHUN-LI": (8, 13), "SAKURA": (8, 16),
    "MORRIGAN": (8, 19), "LEI-LEI": (8, 22), "FELICIA": (12, 13), "TABASA": (12, 16),
    "ZANGIEF": (12, 19), "IBUKI": (12, 22),
}  # fmt: skip
BATTLE_CELLS = (5, 17), (5, 19), (9, 17)  # battle_map.asm
LOW_FIRST = 508  # tiles that this screen leaves free
# The colour hook writes entries 0 to 4 of each palette, so these stay as they are
# during a fade. Palettes 4 to 6, 10, 12, 13 and 15 have more colours of others.
ROWS = (0, 1, 2, 3, 7, 8, 9, 14)
FIRST, COUNT = 5, 11
HIDDEN_ROW = 11
CLASSES = {0: 5, 1: 1, 2: 3, 3: 6}  # pixel value -> level in t114.txt
TOP, LEFT, HEIGHT, WIDTH = 4, 13, 12, 12


def border() -> np.ndarray:
    """The white frame; it must not join the white areas of a picture."""
    b = np.zeros((32, 24), bool)
    b[[0, 30, 31]] = b[:, [0, 23]] = True
    b[[1, 1, 29, 29], [1, 22, 1, 22]] = True
    return b


def portrait(value: np.ndarray, spec: tuple) -> np.ndarray:
    """12-bit colour of every dot."""
    materials, lines = spec
    level = np.vectorize(CLASSES.get)(value)
    inside = np.where(border(), 7, level)
    everywhere = ("_", "R", True, [(0,), (0,), (23,), (31,)], (7,))
    names = paint(inside, {**materials, "_": [0] * 5}, [everywhere, *lines])
    names[border()] = "frame"
    result = np.zeros_like(value)
    for at in np.ndindex(value.shape):
        result[at] = materials[names[at]][LEVELS.index(level[at])]
    return result


def pack(cells: list, count: int) -> tuple:
    """Up to `count` rows of COUNT colours; the row and pixels of each cell."""
    found, code = np.unique(np.concatenate([c.ravel() for c in cells]), return_inverse=True)
    dots = np.array([np.bincount(c, minlength=len(found)) for c in code.reshape(-1, 64)])
    far = colour_distance(found[:, None], found[None])
    sets = [set(np.nonzero(d)[0]) for d in dots]
    packs = [set(s) for s in {frozenset(s) for s in sets}]
    while len(packs) > 1:  # join what has most in common
        pairs = [
            (len(a | b) - max(len(a), len(b)), len(a | b), i, j)
            for i, a in enumerate(packs) for j, b in enumerate(packs[:i])
            if len(a | b) <= COUNT or len(packs) > count
        ]  # fmt: skip
        pairs = [p for p in pairs if p[1] <= COUNT] or pairs
        if not pairs:
            break
        _, _, i, j = min(pairs)
        packs[j] |= packs.pop(i)
    packs = [sorted(p, key=lambda c: -dots[:, c].sum())[:COUNT] for p in packs]

    def cost(p):
        return dots @ far[:, p].min(1)

    costs = np.array([cost(p) for p in packs])
    better = True
    while better:
        better = False
        for i, p in enumerate(packs):
            rest = np.delete(costs, i, 0).min(0) if len(packs) > 1 else 10**9
            for k in range(COUNT):
                for c in range(len(found)):
                    trial = [*p[:k], c, *p[k + 1 :]]
                    one = cost(trial)
                    if np.minimum(rest, one).sum() < costs.min(0).sum():
                        packs[i] = p = trial
                        costs[i], better = one, True
    lists = [sorted({int(found[c]) for c in p}) for p in packs]
    result, wrong = [], 0
    for i, cell in enumerate(cells):
        best = int(costs[:, i].argmin())
        errors = colour_distance(np.array(lists[best])[:, None, None], cell[None])
        wrong += int((errors.min(0) > 0).sum())
        result.append((best, errors.argmin(0) + FIRST))
    return lists, result, wrong


def split(picture: np.ndarray) -> list:
    return [
        picture[y : y + 8, x : x + 8] for y in range(0, 32, 8) for x in range(0, 24, 8)
    ]


def encode_select(capture: dict) -> dict:
    ram, spec = capture["ram"], load(SPEC)
    states = [levels(s)[FADE >> 2, FADE & 3] for s in capture["shades"]]
    if levels(ram[0xFD00:0xFD24])[FADE >> 2, FADE & 3] or max(states) != 15:
        raise ValueError("unexpected shade")
    words = np.frombuffer(ram[0x1000:0x1800], "<u2").reshape(32, 32)

    def value(cells) -> np.ndarray:
        parts = [pixels(tile, word) for tile, word in cells]
        return np.block([parts[i : i + 3] for i in range(0, 12, 3)])

    cells, at = [], []
    for name, (y, x) in PLACES.items():
        places = [(y + j, x + i) for j in range(4) for i in range(3)]
        source = [(ram[0x2000 + (w & 511) * 16 :][:16], w)
                  for w in (int(words[p]) for p in places)]  # fmt: skip
        cells += split(portrait(value(source), spec[name]))
        at += places
    lists, coded, wrong = pack(cells, len(ROWS))
    tiles, low = {bytes(32): 0}, b""
    old = words[TOP : TOP + HEIGHT, LEFT : LEFT + WIDTH].copy()
    new = old.copy()
    for (y, x), (row, dots) in zip(at, coded):
        tile = planar(dots)
        if (y, x) in BATTLE_CELLS:
            word = LOW_FIRST + len(low) // 32
            low += tile
        else:
            word = OWN + tiles.setdefault(tile, len(tiles)) | 0x2000
        new[y - TOP, x - LEFT] = word | ROWS[row] << 9
    sprites, more = b"", []
    for name in "GOUKI", "DAN":  # each has the palette for itself
        source = [(capture["hidden"][name][i : i + 16], 0) for i in range(0, 192, 16)]
        one, dots, bad = pack(split(portrait(value(source), spec[name])), 1)
        sprites += b"".join(planar(d) for _, d in dots)
        more += one
        wrong += bad
    print(wrong, "dots with a near colour")
    tables = b""
    for shade in range(16):  # every row at every brightness
        for row in lists + more:
            colours = [ramp({0: to_rgb(c), 15: rgb("fff")})[shade] for c in row]
            tables += struct.pack(f"<{COUNT}H", *(colours + [0] * COUNT)[:COUNT])
    data = b"".join(tiles)
    parts = [  # the gaps of the ROM are short
        (0x8000 + OWN * 32 + i, data[i : i + 2048]) for i in range(0, len(data), 2048)
    ]
    sums = [hash16(ram[0x2000 + p * 16 : 0x2010 + p * 16]) for p in PROBES]
    return {
        "flags": 0, "blocks": 0, "parts": parts,
        "maps": [(0x1000 + TOP * 64 + LEFT * 2, old, new)], "rows": {},
        "ramps": [], "tables": tables,
        "hashes": (sums[0], sums[1] ^ 0xFFFF), "low": low,
        "hidden": sprites,
        "words": tuple(int(m[0, PLACES["RYU"][1] - LEFT]) for m in (old, new)),
    }  # fmt: skip
