"""Colour the twelve portraits and the losers of the winner screen for T108.

The portraits have five shades. data/palettes/t108.json splits each drawing into
materials: an edit is a material letter, then two corners or a polygon in pixels
of the select screen, then the shades it applies to (default all). "~A" marks
the shade-4 halo that touches the outside. A material maps shade to colour;
where it has a shade 6, the drawing's outer edge still keeps the outline colour.

Inputs are private RAM dumps (64 KiB): select_<fighter>.bin and
versus_<fighter>.bin (left side), and the output holds game tiles. Both stay out
of the repository.
"""

import argparse
import json
from pathlib import Path
import pickle

import numpy as np
from PIL import Image, ImageDraw
from pose_colours import flip, pack, planes
from scipy import ndimage

DATA = Path(__file__).parents[1] / "data/palettes/t108.json"
FIGHTERS = (  # in the game's order
    *("RYU", "KEN", "CHUN-LI", "SAKURA", "MORRIGAN", "LEI-LEI"),
    *("FELICIA", "TABASA", "IBUKI", "ZANGIEF", "DAN", "GOUKI"),
)
SHADES = {4: (0, 6, 5, 4), 5: (0, 6, 4, 3), 6: (0, 6, 3, 1)}  # by palette row
SELECT, LEFT, LIMIT = 299, 141, 11


def cells(ram: bytes, columns: int, first: int) -> list:
    """(x, y, tile from FIRST, palette row, flips) of the portrait cells of the front layer."""
    table = np.frombuffer(ram, "<u2", 1024, 0x1800).reshape(32, 32)[:18, :columns]
    out = []
    for (y, x), word in np.ndenumerate(table):
        word = int(word)
        if word >> 9 & 15 in SHADES and (word & 511) >= first:
            if word >> 13 & 1:
                raise ValueError("portrait cell in tile bank 1")
            out.append((x, y, (word & 511) - first, word >> 9 & 15, word >> 14))
    return out


def tile(ram: bytes, number: int) -> bytes:
    return ram[0x2000 + number * 16 :][:16]


def area(shape: tuple, points: list[str]) -> np.ndarray:
    """Pixels at least half inside a polygon, or a box from two corners."""
    p = [tuple(map(int, q.split(","))) for q in points]
    if len(p) == 2:
        (a, b), (c, d) = p
        p = [(a, b), (c, b), (c, d), (a, d)]
    im = Image.new("1", (shape[1] * 4, shape[0] * 4))
    ImageDraw.Draw(im).polygon([(4 * x, 4 * y) for x, y in p], fill=1)
    fine = np.array(im).reshape(shape[0], 4, shape[1], 4)
    return fine.mean((1, 3)) >= 0.5


def value(colour: str) -> np.ndarray:
    return np.array([int(c, 16) for c in colour])


def reduce(colours: np.ndarray, drawn: np.ndarray, limit: int) -> None:
    """Merge the least visible pair until LIMIT colours are left."""
    while True:
        names, counts = np.unique(colours[drawn], return_counts=True)
        if len(names) <= limit:
            return
        rgb = np.array([value(n) for n in names])
        pairs = [(i, j) for i in range(len(names)) for j in range(i)]
        i, j = min(
            pairs,
            key=lambda p: (
                min(counts[p[0]], counts[p[1]]) * ((rgb[p[0]] - rgb[p[1]]) ** 2).sum()
            ),
        )
        if counts[i] > counts[j]:
            i, j = j, i
        colours[drawn & (colours == names[i])] = names[j]


def materials(shade: np.ndarray, spec: dict) -> np.ndarray:
    drawn = shade > 0
    material = np.where(drawn, spec["base"], "")
    for edit in spec["edits"]:
        name, *points = edit.split()
        if name[0] == "~":
            halo, _ = ndimage.label(shade == 4)
            touching = halo[(shade == 4) & ndimage.binary_dilation(~drawn)]
            material[np.isin(halo, np.unique(touching))] = name[1]
            continue
        shades = points.pop() if "," not in points[-1] else "13456"
        mask = area(shade.shape, points) & np.isin(shade, [int(c) for c in shades])
        material[mask] = name
    return material


def colour(shade: np.ndarray, spec: dict, limit: int) -> np.ndarray:
    drawn = shade > 0
    material = materials(shade, spec)
    inner = ~ndimage.binary_dilation(~drawn)
    out = np.where(drawn, spec["outline"], "").astype("U3")
    for name, text in spec["materials"].items():
        ramp = {int(t[0]): t[1:] for t in text.split()}
        for s in (1, 3, 4, 5, 6):
            mask = (material == name) & (shade == s)
            if s == 6:
                if 6 not in ramp:
                    continue
                mask &= inner
            out[mask] = ramp[min(ramp, key=lambda q: (q != s, abs(q - s), q))]
    reduce(out, drawn, limit)
    return out


def portrait(select: bytes, versus: bytes, spec: dict) -> dict:
    shape = (144, 128)
    shade = np.zeros(shape, int)
    places: dict[int, list] = {}
    for x, y, k, row, flips in cells(select, 16, SELECT):
        at = np.s_[y * 8 : y * 8 + 8, x * 8 : x * 8 + 8]
        shade[at] = np.array(SHADES[row])[flip(planes(tile(select, SELECT + k)), flips)]
        places.setdefault(k, []).append((at, row, flips))
    count = max(places) + 1
    source = [tile(select, SELECT + k) for k in range(count)]

    def split(limit: int):
        out = colour(shade, spec, limit)
        looks = {
            k: [flip(out[at], f).tobytes() for at, _, f in v] for k, v in places.items()
        }
        return out, [k for k, v in looks.items() if len(set(v)) > 1]

    out, shared = split(LIMIT)
    second = None
    if shared:
        # One solid tile in two materials: it gets colour 15 for itself, and the
        # upper cell another palette row.
        out, shared = split(LIMIT - 1)
        (k,) = shared
        solid = [np.unique(out[p[0]]) for p in places[k]]
        if any(len(s) != 1 for s in solid) or solid[1] != solid[-1]:
            raise ValueError("shared tile is not solid")
        second = k, places[k][0][1], solid[0][0], solid[1][0]
    names = sorted(np.unique(out[shade > 0]), key=lambda n: value(n).sum())
    index = np.zeros(shape, "u1")
    for i, n in enumerate(names):
        index[out == n] = 5 + i
    # A number without a cell on the map keeps the plain conversion.
    tiles = [pack(planes(s)) for s in source]
    for k, ((at, _, flips), *_) in places.items():
        tiles[k] = pack(flip(index[at], flips))
    palette = names + ["000"] * (LIMIT - len(names)) + ["000"]
    if second:
        tiles[second[0]] = pack(np.full((8, 8), 15, "u1"))
        palette[10], palette[11] = second[3], second[2]
    # The versus screen shows nine columns and numbers only those tiles.
    crop: dict[int, int] = {}
    rows = {}
    for x, y, number, row, _ in cells(versus, 9, LEFT):
        raw = tile(versus, LEFT + number)
        # The same bits in another palette row are another shade.
        same = [k for k, v in places.items() if source[k] == raw and v[0][1] == row]
        if not same or len({tiles[k] for k in same}) > 1:
            raise ValueError("versus tiles")
        crop.setdefault(number, same[0])
        rows.setdefault(number, row)
    numbers = sorted(crop)
    if numbers != list(range(len(numbers))):
        raise ValueError("versus tiles are not contiguous")
    return {
        "source": source,
        "tiles": tiles,
        "palette": [int(c, 16) for c in palette],
        "rows": [places[k][0][1] if k in places else 0 for k in range(count)],
        "crop": [crop[n] for n in numbers],
        "crop_rows": [rows[n] for n in numbers],
        "second": second and second[:2],
        "preview": out,
    }


def portraits(folder: Path) -> list[dict]:
    specs = json.loads(DATA.read_text())["portraits"]
    return [
        portrait(
            (folder / f"select_{n}.bin").read_bytes(),
            (folder / f"versus_{n}.bin").read_bytes(),
            specs[n],
        )
        for n in FIGHTERS
    ]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dumps", type=Path)
    p.add_argument("output", type=Path, help="private pickle")
    a = p.parse_args()
    result = portraits(a.dumps)
    a.output.write_bytes(pickle.dumps(result))
    for name, r in zip(FIGHTERS, result):
        print(name, len(r["tiles"]), len(r["crop"]), r["second"])
