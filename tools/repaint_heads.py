"""Hair and eyes of a small fighter, dot by dot, in all poses that show them.

data/palettes/t132.json names poses (as in t122.json) with edits "M x0,y0 x1,y1"
(material on a box, limits included), "M<L ..." (only where the colour is one of the
materials L) and "#n x,y x,y" (single dots of colour n). "swap" changes colours of
every tile. Tiles that other fighters show too stay as they are, so give the captures
of all twelve. Captures and the output CSV are private.
"""

import argparse
import json
import pickle
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from portrait_colours import FIGHTERS
from pose_colours import flip, pack, planes, read, specs, write
from repaint_colours import load, windows
from round_end_colours import name

EDITS = Path(__file__).parents[1] / "data/palettes/t132.json"
STRAY = 100  # a few captured frames name the wrong fighter


def edit(pose: dict, output: np.ndarray, edits: list[str], ramps: dict) -> np.ndarray:
    out, source = output.copy(), pose["source"]
    for text in edits:
        what, *points = text.split()
        at = [tuple(map(int, p.split(","))) for p in points]
        if what[0] == "#":
            for x, y in at:
                if not source[y, x]:
                    raise ValueError(f"no dot at {x},{y}")
                out[y, x] = int(what[1:])
            continue
        what, _, only = what.partition("<")
        for (x0, y0), (x1, y1) in zip(at[::2], at[1::2]):
            box = np.s_[y0 : y1 + 1, x0 : x1 + 1]
            new = np.array([0, *ramps[what]])[source[box]]
            old = out[box]
            old_ok = np.isin(old, [c for m in only for c in ramps[m]])
            out[box] = np.where((source[box] > 0) & (old_ok | (not only)), new, old)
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
                learnt[w][int(c)] += pose["n"]
        after.append(out)
    sure = {w: c.most_common(1)[0][0] for w, c in learnt.items() if len(c) == 1}
    votes, seen = {}, Counter()
    for i, pose in enumerate(poses):
        if i not in hand:
            at = pose["source"] > 0
            new = after[i][at]
            for j, w in enumerate(windows(pose["source"], at)):
                new[j] = sure.get(w, new[j])
            after[i] = after[i].copy()
            after[i][at] = new
        weight = pose["n"] * (20 if i in hand else 1)
        rows, mirrored = pose["rows"][0]
        picture = after[i][:, ::-1] if mirrored else after[i]
        front = np.zeros(picture.shape, bool)
        for x, y, flips, raw, _ in rows:
            seen[raw] += pose["n"]
            tile = flip(planes(raw), flips)
            box = slice(y, y + 8), slice(x, x + 8)
            show = (tile > 0) & ~front[box]
            front[box] |= tile > 0
            vote = votes.setdefault(raw, np.zeros((8, 8, 16)))
            where = flip(np.arange(64).reshape(8, 8), flips)
            for dy, dx in zip(*np.nonzero(show)):
                at = where[dy, dx]
                vote[at // 8, at % 8, picture[box][dy, dx]] += weight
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
    for actor, (poses, have) in load(
        a.rom.read_bytes(), a.captures, list(data)
    ).items():
        tiles, _ = repaint(poses, have, specs()[actor], data[actor])
        tiles = {
            raw: v
            for raw, v in tiles.items()
            if seen[raw][actor] > STRAY * (seen[raw].total() - seen[raw][actor])
        }
        result.setdefault(actor, {}).update(tiles)
        print(actor, len(data[actor]["poses"]), "poses by hand,", len(tiles), "tiles")
    write(a.output, result)
