"""Paint the ending and credits pictures from data/palettes/t112.txt.

A picture keeps its original shade per dot; the text file says which material
each dot belongs to. A material has one colour for each shade level:
1 lightest, 3, 4, 5, 6 darkest. Lines of a picture, applied in order:
  = NAME c1 c3 c4 c5 c6     material (12-bit colours)
  NAME P x,y x,y ...        polygon      NAME R x0 y0 x1 y1   box (inclusive)
  NAME E cx cy rx ry        ellipse      NAME F x,y ...       same-level areas
A trailing @135 limits a line to these levels. ! before the kind keeps the exact
shape; otherwise a flat area that lies mostly inside is taken whole, so the
edges follow the drawing.
"""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

LEVELS = (1, 3, 4, 5, 6)


def areas(level: np.ndarray) -> np.ndarray:
    """Label 4-connected areas of one level."""
    h, w = level.shape
    label = np.full((h, w), -1)
    n = 0
    for y in range(h):
        for x in range(w):
            if label[y, x] >= 0:
                continue
            todo = [(y, x)]
            label[y, x] = n
            while todo:
                a, b = todo.pop()
                for c, d in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                    if (
                        0 <= c < h
                        and 0 <= d < w
                        and label[c, d] < 0
                        and level[c, d] == level[a, b]
                    ):
                        label[c, d] = n
                        todo.append((c, d))
            n += 1
    return label


def load(path: Path) -> dict:
    """Picture name: (materials, lines). A leading section * is shared."""
    result, shared, name = {}, {}, None
    for number, line in enumerate(path.read_text().splitlines(), 1):
        line = line.split("#")[0].split()
        if not line:
            continue
        if line[0].startswith("["):
            name = line[0].strip("[]")
            if name != "*":
                result[name] = dict(shared), []
        elif line[0] == "=":
            colours = [int(c, 16) for c in line[2:]]
            if len(colours) != 5:
                raise ValueError(f"line {number}: five colours")
            (shared if name == "*" else result[name][0])[line[1]] = colours
        else:
            levels = LEVELS
            if line[-1][0] == "@":
                levels = tuple(map(int, line.pop()[1:]))
            exact = line[1][0] == "!"
            values = [tuple(map(int, v.split(","))) for v in line[2:]]
            result[name][1].append((line[0], line[1][-1], exact, values, levels))
    return result


def paint(level: np.ndarray, materials: dict, lines: list) -> np.ndarray:
    """Material name of every dot."""
    h, w = level.shape
    label = areas(level)
    size = np.bincount(label.ravel())
    result = np.full((h, w), "", object)
    for name, kind, exact, values, levels in lines:
        if name not in materials:
            raise ValueError(f"unknown material {name}")
        mask = Image.new("L", (w, h))
        draw = ImageDraw.Draw(mask)
        flat = [v[0] for v in values]
        if kind == "P":
            draw.polygon(values, fill=1, outline=1)
        elif kind == "R":
            draw.rectangle(flat, fill=1)
        elif kind == "E":
            x, y, a, b = flat
            draw.ellipse((x - a, y - b, x + a, y + b), fill=1)
        inside = np.array(mask) > 0
        if kind == "F":
            inside = np.isin(label, [label[y, x] for x, y in values])
        elif not exact:
            part = np.bincount(label.ravel(), inside.ravel()) / size
            small = (size < 250)[label] & (level < 5)
            inside = np.where(small & (part[label] >= 0.62), True, inside)
            inside = np.where(small & (part[label] <= 0.3), False, inside)
        result[inside & np.isin(level, levels)] = name
    if (result == "").any():
        raise ValueError("dots without a material")
    return result


ROWS = [*range(8), *range(10, 15)]  # palette rows the text and sprites leave free


def colour_distance(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    a, b = (np.stack([c >> 8, c >> 4 & 15, c & 15], -1).astype(int) for c in (a, b))
    return ((a - b) ** 2 * (3, 5, 2)).sum(-1)


def encode(words: np.ndarray, tiles: list, shades: np.ndarray, lines, materials):
    """Colour one picture. words: its map cells; tiles: their 16-byte patterns;
    shades: level of (palette, pixel value). Returns the masks (one int 0-3 or
    16 bytes of planes 2 and 3), palette row number per cell, the rows, the
    painted picture and the number of dots that got a near colour instead."""
    rows, cols = words.shape
    value = np.zeros((rows * 8, cols * 8), int)
    level = value.copy()
    for (y, x), w in np.ndenumerate(words):
        bits = np.unpackbits(np.frombuffer(tiles[y * cols + x], "u1").reshape(8, 2), 1)
        v = (bits.reshape(8, 2, 8) * [[1], [2]]).sum(1)
        v = v[:, ::-1] if w >> 14 & 1 else v
        v = v[::-1] if w >> 15 else v
        cell = np.s_[y * 8 : y * 8 + 8, x * 8 : x * 8 + 8]
        value[cell], level[cell] = v, np.array(shades[w >> 9 & 15])[v]
    names = paint(level, materials, lines)
    target = np.zeros_like(value)
    for name in set(names.ravel()):
        for colour, one in zip(materials[name], LEVELS):
            target[(names == name) & (level == one)] = colour

    def split(a):
        return a.reshape(rows, 8, cols, 8).swapaxes(1, 2).reshape(rows * cols, 64)

    v, t, n = split(value), split(target), split(names)
    pal = (words.ravel() >> 9 & 15).astype(int)
    slots = sorted({(m, p) for i, p in enumerate(pal) for m in n[i]})
    colours = np.array(
        [
            [materials[m][LEVELS.index(shades[p][k])] for k in range(4)]
            for m, p in slots
        ]
    )
    # error of each dot in each slot; slot 0 cannot show pixel value 0
    error = colour_distance(colours[:, v], t[None]).swapaxes(0, 1)  # cell, slot, dot
    zero = np.where(v == 0, 10**6, 0)

    def cost(row):
        e = error[:, list(row)].copy()
        e[:, 0] += zero
        return e.min(1).sum(1)

    need = {frozenset(slots.index((m, p)) for m in set(n[i])) for i, p in enumerate(pal)}
    chosen = []
    for s in sorted(need, key=lambda s: (-len(s), sorted(s))):
        s = set(sorted(s)[:4])
        fits = [c for c in chosen if len(c | s) <= 4]
        if fits:
            min(fits, key=lambda c: len(c | s)).update(s)
        else:
            chosen.append(set(s))

    def order(s):
        s = (sorted(s) * 4)[:4]
        return min(([a, *s[:i], *s[i + 1 :]] for i, a in enumerate(s)), key=total)

    def total(row):
        return np.minimum(cost(row), 10**5).sum()

    chosen = [order(s) for s in chosen]
    while len(chosen) < len(ROWS):
        chosen.append(list(chosen[0]))
    costs = np.array([cost(c) for c in chosen])
    while len(chosen) > len(ROWS):
        losses = [np.delete(costs, i, 0).min(0).sum() for i in range(len(chosen))]
        i = int(np.argmin(losses))
        del chosen[i]
        costs = np.delete(costs, i, 0)
    best = costs.min(0).sum()
    better = best > 0
    while better:
        better = False
        for i in range(len(chosen)):
            rest = np.delete(costs, i, 0).min(0)
            for k in range(4):
                for s in range(len(slots)):
                    row = [*chosen[i][:k], s, *chosen[i][k + 1 :]]
                    c = cost(row)
                    if np.minimum(rest, c).sum() < best:
                        best = np.minimum(rest, c).sum()
                        chosen[i], costs[i], better = row, c, True
    where = costs.argmin(0)
    masks, shown = [], np.zeros_like(t)
    for i, w in enumerate(words.ravel()):
        row = chosen[where[i]]
        e = error[i, row].copy()
        e[0] += zero[i]
        pick = e.argmin(0)
        shown[i] = colours[row][pick, v[i]]
        k = pick.reshape(8, 8)
        k = k[:, ::-1] if w >> 14 & 1 else k
        k = k[::-1] if w >> 15 else k
        if (k == k[0, 0]).all():
            masks.append(int(k[0, 0]))
        else:
            planes = np.stack([k & 1, k >> 1], 1).astype("u1")
            masks.append(np.packbits(planes, axis=2).tobytes())
    palette = [colours[c].ravel().tolist() for c in chosen]
    image = shown.reshape(rows, cols, 8, 8).swapaxes(1, 2).reshape(value.shape)
    return masks, where.tolist(), palette, image, int((shown != t).sum())
