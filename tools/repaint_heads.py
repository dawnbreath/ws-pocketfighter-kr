"""Hair and eyes of a small fighter, dot by dot, in all poses that show them.

data/palettes/t132.json names poses (as in t122.json) with edits "M x0,y0 x1,y1"
(material on a box, limits included), "M/3 ..." (only its darkest dots), "M<L ..." (only where the colour is one of the
materials L), "#n x,y x,y" (single dots of colour n) and "= x0,y0 x1,y1" (keep this box as edited). "swap" changes colours of
every tile, "join" gives an area between outlines one material where it is cut along
sprite borders, "spread" gives hair its dark edge, "line" keeps a black belt to the dark dots, "eyes" is
the colour of eyes and brows (looked for in skin near the material "hair"). Tiles that
other fighters show too stay as they are, so give the captures of all twelve. Captures
and the output CSV are private.
"""

import argparse
import json
import pickle
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from portrait_colours import FIGHTERS
from pose_colours import flip, pack, planes, read, specs, write
from repaint_colours import load, windows
from round_end_colours import name
from scipy import ndimage

EDITS = Path(__file__).parents[1] / "data/palettes/t132.json"
STRAY = 100  # a few captured frames name the wrong fighter


def edit(pose: dict, output: np.ndarray, edits: list[str], ramps: dict) -> np.ndarray:
    out, source = output.copy(), pose["source"]
    for text in edits:
        what, *points = text.split()
        if what == "=":  # see kept()
            continue
        at = [tuple(map(int, p.split(","))) for p in points]
        if what[0] == "#":
            for x, y in at:
                if not source[y, x]:
                    raise ValueError(f"no dot at {x},{y}")
                out[y, x] = int(what[1:])
            continue
        what, _, only = what.partition("<")
        what, _, shades = what.partition("/")
        for (x0, y0), (x1, y1) in zip(at[::2], at[1::2]):
            box = np.s_[y0 : y1 + 1, x0 : x1 + 1]
            new = np.array([0, *ramps[what]])[source[box]]
            old = out[box]
            old_ok = np.isin(old, [c for m in only for c in ramps[m]])
            shade_ok = np.isin(source[box], [int(c) for c in shades or "123"])
            out[box] = np.where(shade_ok & (old_ok | (not only)), new, old)
    return out


def kept(edits: list[str], shape: tuple) -> np.ndarray:
    """Dots inside of "= x0,y0 x1,y1": as edited, without join and eyes."""
    out = np.zeros(shape, bool)
    for text in edits:
        what, *points = text.split()
        if what == "=":
            at = [tuple(map(int, p.split(","))) for p in points]
            for (x0, y0), (x1, y1) in zip(at[::2], at[1::2]):
                out[y0 : y1 + 1, x0 : x1 + 1] = True
    return out


def sprites(pose: dict) -> np.ndarray:
    """Which sprite shows each dot (-1: none)."""
    rows, mirrored = pose["rows"][0]
    shown = np.full(pose["source"].shape, -1)
    picture = shown[:, ::-1] if mirrored else shown
    for i, (x, y, flips, raw, _) in enumerate(rows):
        box = np.s_[y : y + 8, x : x + 8]
        dots = flip(planes(raw), flips) > 0
        picture[box] = np.where(dots & (picture[box] < 0), i, picture[box])
    return shown


def spread(pose: dict, out: np.ndarray, ramps: dict) -> np.ndarray:
    """Hair also on the dark dots of skin that touch it (at most two dots deep)."""
    out, skin, hair = out.copy(), ramps["S"][2], ramps["H"]
    for _ in range(2):
        at = np.pad(np.isin(out, hair), 1)
        near = at[:-2, 1:-1] | at[2:, 1:-1] | at[1:-1, :-2] | at[1:-1, 2:]
        out[(out == skin) & near] = hair[2]
    return out


def line(out: np.ndarray, source: np.ndarray, ramps: dict) -> np.ndarray:
    """The black belt only on dark dots; its other dots go to what is next to them."""
    out = out.copy()
    wrong = (out == ramps["K"][2]) & (source < 3)
    if not wrong.any():
        return out
    shade = np.zeros((len(ramps), 16), bool)
    for row, (m, ramp) in zip(shade, ramps.items()):
        row[ramp] = m not in "K"
    shade[:, ramps["K"][2]] = False  # black says nothing about the material
    known = (source > 0) & shade.any(0)[out]
    if known.any():
        y, x = ndimage.distance_transform_edt(~known, return_indices=True)[1]
        kind = shade.argmax(0)[out[y, x]]
        table = np.array([[0, *ramp] for ramp in ramps.values()])
        out = np.where(wrong, table[kind, source], out)
    return out


def join(pose: dict, out: np.ndarray, ramps: dict) -> np.ndarray:
    """One material for an area between outlines that is cut along sprite borders."""
    out, source, shown = out.copy(), pose["source"], sprites(pose)
    kind = np.full(16, "", object)
    for m, ramp in ramps.items():
        for c in ramp:
            kind[c] = kind[c] or m
    dark = source == 3
    solid = ndimage.binary_opening(dark, np.ones((3, 3)))
    for area in ((source > 0) & ~dark, solid):
        labels, n = ndimage.label(area)
        for i in range(1, n + 1):
            at = labels == i
            total = at.sum()
            if total < 10:
                continue
            count = Counter(kind[out[at]])
            (best, most), *rest = count.most_common()
            if not rest or not best or most < 0.6 * total:
                continue
            seam = other = 0
            for a, b in ((np.s_[1:], np.s_[:-1]), (np.s_[:, 1:], np.s_[:, :-1])):
                cut = at[a] & at[b] & (kind[out[a]] != kind[out[b]])
                seam += (cut & (shown[a] != shown[b])).sum()
                other += (cut & (shown[a] == shown[b])).sum()
            if seam >= 2 and seam >= 2 * other:
                new = np.array([0, *ramps[best]])[source]
                out[at] = np.where(kind[out[at]] == best, out[at], new[at])
    return out


def eyes(out: np.ndarray, source: np.ndarray, data: dict, ramps: dict) -> np.ndarray:
    """Eyes and brows: small dark areas inside of skin, close to the hair."""
    new, dark = out.copy(), data["eyes"]
    out, source = np.pad(out, 1), np.pad(source, 1)
    lines = (out == ramps["S"][2]) & (source == 3)
    skin = np.isin(out, ramps["S"]) & (source > 0)
    hair = np.isin(out, ramps[data.get("hair", "H")]) & (source > 0)
    eye = (out == dark) & (source == 3)
    face = skin | hair | eye

    def near(dots: np.ndarray, size: int) -> np.ndarray:
        return ndimage.uniform_filter(dots.astype(float), size) * size * size

    hairs, lights, eye_dots = near(hair, 13), near(skin & ~lines, 9), near(eye, 11)
    around = np.ones((3, 3))
    labels, _ = ndimage.label(lines, around)
    for i, box in enumerate(ndimage.find_objects(labels), 1):
        at = labels == i
        count = at.sum()
        if not 2 <= count <= 14 or max(s.stop - s.start for s in box) > 7:
            continue
        ring = ndimage.binary_dilation(at, around) & ~at
        if (source[ring] == 0).any():
            continue
        if face[ring].mean() < 0.8 or skin[ring].mean() < 0.6:
            continue
        y, x = map(int, ndimage.center_of_mass(at))
        done = eye_dots[y, x] > 3 and count < 4  # the mouth below painted eyes
        if hairs[y, x] >= 14 and lights[y, x] >= 20 and not done:
            new[at[1:-1, 1:-1]] = dark
    return new


def outline(out: np.ndarray, source: np.ndarray, data: dict) -> np.ndarray:
    """Dark lines: thin lines of the colours "lines", and "edge" next to nothing."""
    out = out.copy()
    filled = np.pad((out == data["lines"][0]) & (source == 2), 1)
    block = filled[:-1, :-1] & filled[1:, :-1] & filled[:-1, 1:] & filled[1:, 1:]
    thick = block[:-1, :-1] | block[1:, :-1] | block[:-1, 1:] | block[1:, 1:]
    thin = np.isin(out, data["lines"]) & ((source == 3) | ~thick)
    empty = np.pad(source == 0, 1, constant_values=True)
    side = empty[:-2, 1:-1] | empty[2:, 1:-1] | empty[1:-1, :-2] | empty[1:-1, 2:]
    out[thin | (np.isin(out, data["edge"]) & (source == 3) & side)] = data["to"]
    return out


def owners(captures: list[Path]) -> dict:
    """{tile: {fighter: frames}}."""
    seen = defaultdict(Counter)
    for path in captures:
        for (k, cells), (frames, *_) in pickle.loads(path.read_bytes()).items():
            for raw in {c[3] for c in cells}:
                seen[raw][FIGHTERS[k]] += frames
    return seen


def repaint(poses: list, have: dict, spec: dict, data: dict) -> tuple[dict, list]:
    """Changed tiles {source: (4bpp tile, frames)} and the final pictures."""
    swap = np.arange(16)
    for old, new in data["swap"]:
        swap[old] = new
    ramps = {**spec["materials"], **data["ramps"]}
    if missing := set(data["poses"]) - {name(p) for p in poses}:
        raise ValueError(f"no such pose: {missing}")
    after, learnt, hand = [], defaultdict(Counter), set()
    for i, pose in enumerate(poses):
        base = swap[pose["output"]]
        out = base
        if name(pose) in data["poses"]:
            hand.add(i)
            out = edit(pose, base, data["poses"][name(pose)], ramps)
            at = out != base
            for w, c in zip(windows(pose["source"], at), out[at]):
                if len(set(w)) > 1:  # a plain area says nothing about what it is
                    learnt[w][int(c)] += pose["n"]
        after.append(out)
    sure = {w: c.most_common(1)[0][0] for w, c in learnt.items() if len(c) == 1}
    votes, seen = {}, Counter()
    for i, pose in enumerate(poses):
        by_hand = after[i]
        if i not in hand:
            at = pose["source"] > 0
            new = after[i][at]
            for j, w in enumerate(windows(pose["source"], at)):
                new[j] = sure.get(w, new[j])
            after[i] = after[i].copy()
            after[i][at] = new
        if data.get("join"):
            if data.get("spread"):
                after[i] = spread(pose, after[i], ramps)
            after[i] = join(pose, after[i], ramps)
        if data.get("line"):
            after[i] = line(after[i], pose["source"], ramps)
        if "eyes" in data:
            after[i] = eyes(after[i], pose["source"], data, ramps)
        if "outline" in data:
            after[i] = outline(after[i], pose["source"], data["outline"])
        if i in hand:
            keep = kept(data["poses"][name(pose)], after[i].shape)
            after[i] = np.where(keep, by_hand, after[i])
        weight = pose["n"] * (20 if i in hand else 1)
        rows, mirrored = pose["rows"][0]
        picture = after[i][:, ::-1] if mirrored else after[i]
        front = np.zeros(picture.shape, bool)
        for x, y, flips, raw, _ in rows:
            seen[raw] += pose["n"]
            tile = flip(planes(raw), flips)
            plain = tile.min() == tile.max()
            box = slice(y, y + 8), slice(x, x + 8)
            show = (tile > 0) & ~front[box]
            front[box] |= tile > 0
            vote = votes.setdefault(raw, np.zeros((8, 8, 16)))
            where = flip(np.arange(64).reshape(8, 8), flips)
            for dy, dx in zip(*np.nonzero(show)):
                at = where[dy, dx]
                vote[at // 8, at % 8, picture[box][dy, dx]] += (
                    pose["n"] if plain else weight
                )
    result = {}
    for raw, vote in votes.items():
        old = swap[planes(have[raw])]
        new = np.where(vote.any(-1), vote.argmax(-1), old)
        out = pack(np.where(planes(raw) > 0, new, 0))
        if out != have[raw]:
            result[raw] = out, seen[raw]
    return result, after


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("rom", type=Path)
    p.add_argument("captures", type=Path, nargs="+", help="pickles of fights")
    p.add_argument("--painted", type=Path, required=True, help="CSV to add to")
    p.add_argument("--output", type=Path, required=True, help="private CSV")
    a = p.parse_args()
    result = read(a.painted)
    data = json.loads(EDITS.read_text())
    seen = owners(a.captures)
    found = load(a.rom.read_bytes(), a.captures, list(data))
    with ProcessPoolExecutor(4) as pool:
        jobs = {
            actor: pool.submit(repaint, *found[actor], specs()[actor], data[actor])
            for actor in found
        }
    for actor, job in jobs.items():
        tiles, _ = job.result()
        shared = {
            raw
            for raw in tiles
            if seen[raw][actor] <= STRAY * (seen[raw].total() - seen[raw][actor])
        }
        # 0 frames: other fighters show it too, only this one gets the colours
        tiles = {
            raw: (out, 0 if raw in shared else n) for raw, (out, n) in tiles.items()
        }
        result.setdefault(actor, {}).update(tiles)
        print(actor, len(data[actor]["poses"]), "poses by hand,", end=" ")
        print(len(tiles), "tiles,", len(shared), "of them shared")
    write(a.output, result)
