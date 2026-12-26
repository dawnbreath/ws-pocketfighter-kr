"""Encode the scenes of the opening film for src/opening.asm.

Input is a private capture: scene -> ram (64 KiB), shades (every state of the
bytes FD00-FD23 in the scene), scroll (x, y of the front map) and sprites (list
of tile word, y, x). Materials come from data/palettes/t113.txt.
"""

from dataclasses import dataclass, field
from pathlib import Path
import struct

import numpy as np

from class_table import hash16
from ending_colours import LEVELS, colour_distance, load, paint

SPEC = Path(__file__).parents[1] / "data/palettes/t113.txt"
PROBES = 25, 100
BACK, FRONT = 0x1000, 0x1800
OWN = 64  # first own tile in bank 1, at 0x8800
# battle_map.asm would take tile bank 1 in these cells for a stage
BATTLE_CELLS = (5, 17), (5, 19), (6, 23), (9, 17)
LOW_TILES = 508
FADE = 10 * 4 + 1  # black, and row 10 has the same shades in every scene
HEX = "fff eef ccf b9e 97c 759 436 113"  # for levels 15 13 11 9 7 5 3 0
LINES = {
    "blue": HEX.replace("b9e", "8be").replace("97c", "58c").replace("759", "359"),
    "purple": HEX,
    "warm": "fff ffd fea fc7 e94 b62 631 200",
    "teal": "fff eff cff 9ee 5bb 388 144 022",
    "gold": "fff fff ffb fe7 eb4 b72 631 310",
    "red": "fff fee fdb fa8 d54 a22 511 200",
    "night": "fff ffd fea ca7 875 125 013 000",
    "bat": "fff fce c9e 96c 648 435 213 101",
    "spark": "fff fff eff cef 9ce 68b 347 113",
    "book": "fff ffc fe9 fb5 c83 952 421 200",
}
LOW = {15: 1, 13: 1, 11: 1, 9: 3, 7: 4, 5: 5, 3: 6}
SUNNY = {**LOW, 11: 3, 9: 4}
GEM = {15: 1, 5: 5, 3: 6}
PALE = {15: 1, 13: 3, 11: 4, 9: 5, 7: 6}


@dataclass
class Scene:
    figures: list  # name, "front"/"back"/"sprites", levels
    plain: dict = field(default_factory=dict)  # row -> ramp of its four shades
    free: list = field(default_factory=lambda: [*range(16)])
    flags: int = 1
    tiles: list = field(default_factory=list)  # first, number, 1 = opaque


SCENES = {
    "MOON": Scene(
        [("ROCK", "front", LOW)],
        {0: "night", 1: "night", 2: "night", 4: "logo", 5: "logo", 6: "logo"},
        [10, 11],
        3,
        [(0, 191, 1), (191, 147, 0)],
    ),
    "KENRYU": Scene([("KENRYU", "front", LOW)], {0: "blue"}, tiles=[(0, 18, 1), (18, 1, 0)]),
    "MORRIGAN": Scene(
        [("MORRIGAN", "front", LOW)],
        {0: "purple", 12: "bat", 13: "bat", 14: "spark", 15: "spark"},
        tiles=[(0, 10, 1), (384, 32, 0)],
    ),
    "SYRINGE": Scene([], flags=0, tiles=[(0, 124, 1), (124, 187, 0)]),
    "MERCY": Scene([], flags=0, tiles=[(0, 284, 1), (383, 65, 0)]),
    "GEMS": Scene([("GEMS", "sprites", GEM)], {0: "purple"}, tiles=[(0, 198, 1)]),
    "PAIR1": Scene(
        [("FELICIA", "front", LOW), ("CHUNLI", "sprites", LOW)], {0: "warm"},
        tiles=[(0, 18, 1), (18, 1, 0)],
    ),
    "PAIR2": Scene(
        [("LEILEI", "front", LOW), ("IBUKI", "sprites", LOW)], {0: "teal"},
        tiles=[(0, 18, 1), (18, 1, 0)],
    ),
    "TABASA": Scene(
        [("TABASA", "front", LOW)],
        {0: "gold", 1: "gold", 2: "gold", 9: "book", 13: "spark"},
        tiles=[(0, 211, 1), (384, 32, 0)],
    ),
    "ZANGIEF": Scene([("ZANGIEF", "front", LOW)], {0: "red"}, tiles=[(0, 10, 1)]),
    "BEACH": Scene([("BEACH", "back", SUNNY)]),
    "TITLE": Scene([("TITLE", "back", PALE)], free=[2, 3], flags=0, tiles=[(0, 338, 0)]),
}


def rgb(text: str) -> np.ndarray:
    return np.array([int(c, 16) for c in text], float)


def ramp(points: dict) -> tuple:
    """16 colours between the given levels."""
    at = sorted(points)
    parts = [np.interp(range(16), at, [points[a][i] for a in at]) for i in range(3)]
    return tuple(
        int(r) << 8 | int(g) << 4 | int(b) for r, g, b in np.rint(np.stack(parts, 1))
    )


def line_ramp(text: str) -> tuple:
    return ramp(dict(zip((15, 13, 11, 9, 7, 5, 3, 0), map(rgb, text.split()))))


def to_rgb(colour: int) -> np.ndarray:
    return np.array([colour >> 8, colour >> 4 & 15, colour & 15], float)


def levels(shades: bytes) -> np.ndarray:
    """Level of (palette, pixel value)."""
    lut = [15 - (shades[i >> 1] >> 4 * (i & 1) & 15) for i in range(8)]
    words = struct.unpack_from("<16H", shades, 4)
    return np.array([[lut[w >> 4 * k & 7] for k in range(4)] for w in words])


def pixels(tile: bytes, word: int) -> np.ndarray:
    bits = np.unpackbits(np.frombuffer(tile, "u1").reshape(8, 2), 1).reshape(8, 2, 8)
    v = bits[:, 0] + 2 * bits[:, 1]
    v = v[:, ::-1] if word & 0x4000 else v
    return (v[::-1] if word & 0x8000 else v).astype(int)


def planar(value: np.ndarray) -> bytes:
    planes = np.stack([value >> b & 1 for b in range(4)], 1).astype("u1")
    return np.packbits(planes, axis=2).tobytes()


class Encoder:
    def __init__(self, name: str, scene: Scene, capture: dict, spec: dict, title):
        self.name, self.scene, self.ram = name, scene, capture["ram"]
        self.capture, self.spec, self.title = capture, spec, title
        self.ramps, self.rows, self.wrong = {}, {}, 0
        states = np.array([levels(s) for s in capture["shades"]])
        self.base = levels(self.ram[0xFD00:0xFD24])
        self.track = [tuple(states[:, p, k]) for p in range(16) for k in range(4)]
        self.first = {}
        # rows that the scene does not use keep values of the screen before it
        used = self.used_rows()
        for i in sorted(range(64), key=lambda i: (i >> 2 not in used, i)):
            self.first.setdefault(self.track[i], i)
        if not scene.figures:
            return
        # a shade that is black in the scene and white between the scenes
        self.fade = FADE
        t = self.track[FADE]
        if self.base[FADE >> 2, FADE & 3] or max(t) != 15 or min(t):
            raise ValueError("unexpected shade")
        self.first[t] = FADE

    def used_rows(self) -> set:
        rows = {8 + (w >> 9 & 7) for w, _, _ in self.capture["sprites"]}
        for base in BACK, FRONT:
            words = np.frombuffer(self.ram[base : base + 0x800], "<u2")
            for row in range(16):
                # one tile only: empty cells
                if len(set(words[words >> 9 & 15 == row] & 511)) > 1:
                    rows.add(row)
        return rows

    def entry(self, colours: tuple, index: int) -> int:
        number = self.ramps.setdefault(colours, len(self.ramps))
        return number << 8 | self.first[self.track[index]]

    def shaded(self, material: list, which: dict, index: int) -> int:
        """Entry for a material at shade register `index`."""
        level = self.base[index >> 2, index & 3]
        if level == 15:  # static while the scene is shown
            points = {0: to_rgb(material[0]), 15: rgb("fff")}
            return self.entry(ramp(points), self.fade)
        points = {
            v: to_rgb(material[LEVELS.index(c)]) for v, c in which.items() if v < 15
        }
        points[0] = to_rgb(material[-1]) / 2
        points[15] = rgb("fff")
        return self.entry(ramp(points), index)

    def colour(self, entry: int) -> int:
        level = self.base[(entry & 255) >> 2, entry & 3]
        return list(self.ramps)[entry >> 8][level]

    def pattern(self, word: int) -> np.ndarray:
        at = 0x2000 + (word & 511) * 16
        return pixels(self.ram[at : at + 16], word)

    def painted(self, name: str, level: np.ndarray, which: dict, move) -> np.ndarray:
        materials, lines = self.spec[name]
        moved = [
            (m, kind, exact, shift(kind, points, *move) if move else points, at)
            for m, kind, exact, points, at in lines
        ]
        classes = np.vectorize(lambda v: which.get(int(v), 7))(level)
        everywhere = [(0,), (0,), (level.shape[1],), (level.shape[0],)]
        lines = [("_", "R", True, everywhere, (7,)), *moved]
        return paint(classes, {**materials, "_": [0] * 5}, lines)

    def cells(self, entries: list, rows: dict | None, opaque: bool) -> list:
        """Rows for tiles given as 8x8 arrays of entries (-1 transparent).
        `rows`: fixed row of each tile, or None. Returns row and pixels."""
        first = 1  # index 0 is transparent
        need = [frozenset(set(e.ravel().tolist()) - {-1}) for e in entries]
        if rows is None:
            packs = []
            for s in sorted(set(need), key=lambda s: (-len(s), sorted(s))):
                fits = [p for p in packs if len(p | s) <= 15]
                if fits:
                    min(fits, key=lambda p: len(p | s) - len(p)).update(s)
                else:
                    packs.append(set(sorted(s)[:15]))
            free = [r for r in self.scene.free if r not in self.rows]
            while len(packs) > len(free):  # near colours instead
                a = min(packs, key=len)
                packs.remove(a)
                b = min(packs, key=lambda p: len(p | a))
                b.update(sorted(a - b)[: 15 - len(b)])
            numbers = free[: len(packs)]
        else:
            numbers = sorted(set(rows))
            packs = [set() for _ in numbers]
            for r, s in zip(rows, need):
                packs[numbers.index(r)] |= s
            for i, p in enumerate(packs):
                if len(p) > 15:
                    count = {
                        e: sum((x == e).sum() for x, r in zip(entries, rows)
                               if r == numbers[i])
                        for e in p
                    }
                    packs[i] = set(sorted(p, key=lambda e: -count[e])[:15])
        lists = [sorted(p) for p in packs]
        for r, p in zip(numbers, lists):
            self.rows[r] = [p[0]] + p
        result = []
        for i, (e, s) in enumerate(zip(entries, need)):
            options = range(len(lists)) if rows is None else [numbers.index(rows[i])]
            best = None
            for o in options:
                index = {x: first + lists[o].index(x) for x in s & packs[o]}
                loss = 0
                for x in s - packs[o]:
                    near = colour_distance(
                        np.array([self.colour(y) for y in lists[o]]),
                        np.array(self.colour(x)),
                    )
                    index[x] = first + int(near.argmin())
                    loss += int(near.min()) * int((e == x).sum()) + 1
                if best is None or loss < best[0]:
                    bad = sum(int((e == x).sum()) for x in s - packs[o])
                    best = loss, o, index, bad
            _, o, index, bad = best
            self.wrong += bad
            index[-1] = 0
            v = np.vectorize(index.get)(e)
            result.append((numbers[o], v))
        return result

    def map_figure(self, name: str, layer: str, which: dict) -> tuple:
        """Own tiles for a map; its place, words and tiles."""
        base = FRONT if layer == "front" else BACK
        words = np.frombuffer(self.ram[base : base + 0x800], "<u2").reshape(32, 32)
        level = np.full((256, 256), -1)
        index = level.copy()
        for (y, x), w in np.ndenumerate(words):
            v, p = self.pattern(int(w)), int(w) >> 9 & 15
            cell = np.s_[y * 8 : y * 8 + 8, x * 8 : x * 8 + 8]
            clear = (v == 0) & bool(p & 4)
            level[cell] = np.where(clear, -1, self.base[p][v])
            index[cell] = np.where(clear, -1, p * 4 + v)
        kinds, counts = np.unique(words, return_counts=True)
        ys, xs = np.nonzero(words != kinds[counts.argmax()])
        if name == "ROCK":
            ys, xs = (v // 8 for v in np.nonzero(level >= 0))
        y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
        if layer == "back":
            # the beach scrolls down and shows the rows below the picture
            y0, y1, x0, x1 = 0, 31 if name == "BEACH" else 17, 0, 31
        if name == "TITLE":
            y0 = 9
        move = None
        if layer == "front":
            move = [s - 256 if s > 127 else s for s in self.capture["scroll"]]
        names = self.painted(name, level, which, move)
        materials = self.spec[name][0]
        table = {}
        entries = []
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                cell = np.s_[y * 8 : y * 8 + 8, x * 8 : x * 8 + 8]
                e = np.full((8, 8), -1)
                for at in np.ndindex(8, 8):
                    i, n = int(index[cell][at]), names[cell][at]
                    if i >= 0:
                        if (n, i) not in table:
                            table[n, i] = self.shaded(materials[n], which, i)
                        e[at] = table[n, i]
                entries.append(e)
        shown = [i for i, e in enumerate(entries) if (e >= 0).any()]
        coded = self.cells([entries[i] for i in shown], None, layer == "back")
        tiles, numbers, low = [bytes(32)], {bytes(32): 0}, b""
        old = words[y0 : y1 + 1, x0 : x1 + 1].copy()
        new = old.copy()
        if layer == "front":  # empty cells of the picture
            new[old != kinds[counts.argmax()]] = OWN | 0x2000
        for i, (row, value) in zip(shown, coded):
            tile = planar(value)
            y, x = divmod(i, x1 - x0 + 1)
            if layer == "back" and (y + y0, x + x0) in BATTLE_CELLS:
                if name == "TITLE":  # its scores need the low tiles: left as it is
                    continue
                new[y, x] = LOW_TILES + len(low) // 32 | row << 9
                low += tile
                continue
            if tile not in numbers:
                numbers[tile] = len(tiles)
                tiles.append(tile)
            new[divmod(i, x1 - x0 + 1)] = OWN + numbers[tile] | row << 9 | 0x2000
        place = base + y0 * 64 + x0 * 2
        return place, old, new, b"".join(tiles), low

    def sprite_figure(self, name: str, which: dict) -> tuple:
        """The tiles of a sprite figure; their 32-tile blocks are protected."""
        level = np.full((160, 256), -1)
        sprites = self.capture["sprites"]
        for w, y, x in reversed(sprites):
            v, p = self.pattern(w), 8 + (w >> 9 & 7)
            for (b, a), k in np.ndenumerate(v):
                if not (k == 0 and p & 4) and y + b < 160 and x + a < 256:
                    level[y + b, x + a] = self.base[p][k]
        names = self.painted(name, level, which, None)
        materials = self.spec[name][0]
        entries, rows, words = [], [], []
        for w, y, x in sprites:
            v, p = self.pattern(w), 8 + (w >> 9 & 7)
            e = np.full((8, 8), -1)
            for (b, a), k in np.ndenumerate(v):
                if not (k == 0 and p & 4):
                    n = names[y + b, x + a]
                    if name == "GEMS":  # three shapes of four tiles each
                        n = list(materials)[-3:][(w & 511) - 386 >> 3]
                    e[b, a] = self.shaded(materials[n], which, p * 4 + int(k))
            entries.append(e)
            rows.append(p)
            words.append(w)
        used = {}
        for w, (_, value) in zip(words, self.cells(entries, rows, False)):
            value = value[:, ::-1] if w & 0x4000 else value
            used[w & 511] = planar(value[::-1] if w & 0x8000 else value)
        blocks = sorted({t >> 5 for t in used})
        data = b""
        for t in range(min(used), max(used) + 1):
            data += used.get(t) or planar(self.pattern(t))
        mask = sum(1 << b for b in range(blocks[0], blocks[-1] + 1))
        return mask, 0x4000 + min(used) * 32, data

    def encode(self) -> dict:
        for row, ink in self.scene.plain.items():
            four = []
            for k in range(4):
                if ink == "logo":
                    ram = self.title
                    then = levels(ram[0xFD00:0xFD24])[row]
                    at = 0xFE00 + row * 32
                    colours = struct.unpack_from("<4H", ram, at)
                    points = {
                        int(v): to_rgb(c) for v, c in zip(then[1:], colours[1:])
                    }
                    points.setdefault(0, points[min(points)] / 2)
                    bright = points.pop(15, None)
                    points[15] = rgb("fff")
                    i = row * 4 + k
                    if self.base[row][k] == 15 and bright is not None:
                        four.append(
                            self.entry(ramp({0: bright, 15: rgb("fff")}), self.fade)
                        )
                        continue
                    four.append(self.entry(ramp(points), i))
                else:
                    four.append(self.entry(line_ramp(LINES[ink]), row * 4 + k))
            self.rows[row] = four + [four[0]]
        parts, maps, mask = [], [], 0
        front = np.frombuffer(self.ram[FRONT : FRONT + 0x800], "<u2")
        kinds, counts = np.unique(front, return_counts=True)
        blank = [(int(kinds[counts.argmax()]) & 511, 1, 0)] * (self.scene.flags & 1)
        for first, number, opaque in self.scene.tiles + blank:
            parts.append((0x4000 + first * 32, (opaque, 0x2000 + first * 16, number * 16)))
        for name, layer, which in self.scene.figures:
            if layer == "sprites":
                more, at, data = self.sprite_figure(name, which)
                mask |= more
                parts.append((at, data))
        for name, layer, which in self.scene.figures:
            if layer != "sprites":
                place, old, new, data, low = self.map_figure(name, layer, which)
                maps.append((place, old, new))
                parts.insert(0, (0x8000 + OWN * 32, data))
                if low:
                    parts.append((0x4000 + LOW_TILES * 32, low))
                    mask |= 1 << (LOW_TILES >> 5)
        return {
            "flags": self.scene.flags, "blocks": mask, "parts": parts,
            "maps": maps, "rows": self.rows, "ramps": list(self.ramps),
            "wrong": self.wrong,
        }


def shift(kind: str, points: list, dx: int, dy: int) -> list:
    flat = [v[0] for v in points] if kind in "RE" else None
    if kind == "R":
        x0, y0, x1, y1 = flat
        return [(x0 + dx if x0 else -99,), (y0 + dy if y0 else -99,),
                (x1 + dx if x1 < 220 else 999,), (y1 + dy if y1 < 143 else 999,)]
    if kind == "E":
        return [(flat[0] + dx,), (flat[1] + dy,), (flat[2],), (flat[3],)]
    return [(x + dx, y + dy) for x, y in points]


def felicia_row(encoder: Encoder, palette: list) -> None:
    """Her palette of the fights, with the fades of the film."""
    encoder.rows[12] = [
        encoder.entry(ramp({0: to_rgb(c), 15: rgb("fff")}), encoder.fade)
        for c in palette
    ]


def encode_all(captures: dict, felicia: list) -> dict:
    spec, result = load(SPEC), {}
    for name, scene in SCENES.items():
        e = Encoder(name, scene, captures[name], spec, captures["TITLE"]["ram"])
        if name == "MOON":
            felicia_row(e, felicia)
        sums = [
            hash16(captures[name]["ram"][0x2000 + p * 16 : 0x2010 + p * 16])
            for p in PROBES
        ]
        result[name] = {**e.encode(), "hashes": sums}
    return result
