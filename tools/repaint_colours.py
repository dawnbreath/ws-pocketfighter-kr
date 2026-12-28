"""Repaint poses in which clothes or accessories look like skin, for T110.

Starts from what a built ROM shows in captured fights, applies the hand edits in
data/palettes/t110.json (format as in t107.json) and copies every changed dot to
the other poses that show the same drawing around it. Captures (as for
battle_colours.py, but with every pose) and the output CSV are private.
"""

import argparse
import json
import pickle
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import rebuild_t109
import rebuild_t122
from fighter_contexts import T105_CONTEXTS
from portrait_colours import FIGHTERS
from pose_colours import draw, flip, lookup, pack, paint, planes, specs, write
from rebuild_t105 import plain
from round_end_colours import existing, name

EDITS = Path(__file__).parents[1] / "data/palettes/t110.json"
AROUND = 4  # dots on each side that must agree before a colour is copied


def load(rom: bytes, captures: list[Path], only: list[str]) -> dict:
    """Poses with the colours of ROM, facing one way, most frequent first."""
    shown = (rebuild_t122 if len(rom) > 1 << 22 else rebuild_t109).shown
    found, tiles = defaultdict(dict), defaultdict(dict)
    for path in captures:
        for (k, cells), (frames, *_) in pickle.loads(path.read_bytes()).items():
            actor = FIGHTERS[k]
            if actor not in only:
                continue
            have, rows = tiles[actor], []
            for x, y, flips, raw in cells:
                if raw not in have:
                    row = shown(rom, raw, T105_CONTEXTS[actor])
                    have[raw] = row or plain(raw)
                rows.append((x, y, flips, raw, have[raw]))
            source, output = draw(rows)
            mirrored = sum(r[2] & 1 for r in rows) * 2 > len(rows)
            if mirrored:
                source, output = source[:, ::-1], output[:, ::-1]
            pose = found[actor].setdefault(
                (source.shape, source.tobytes()),
                {"n": 0, "source": source, "output": output, "rows": []},
            )
            pose["n"] += frames
            pose["rows"].append((rows, mirrored))
    poses = {a: sorted(p.values(), key=lambda q: -q["n"]) for a, p in found.items()}
    return {a: (poses[a], tiles[a]) for a in poses}


def windows(source: np.ndarray, at: np.ndarray) -> list[bytes]:
    r = AROUND
    view = np.lib.stride_tricks.sliding_window_view(
        np.pad(source, r), (2 * r + 1, 2 * r + 1)
    )
    return [w.tobytes() for w in view[at]]


def repaint(poses: list, have: dict, spec: dict, edits: dict) -> tuple[dict, list]:
    """Changed tiles {source: (4bpp tile, frames)} and the final labels."""
    names, lut = "".join(spec["materials"]), lookup(spec)
    if missing := set(edits) - {name(p) for p in poses}:
        raise ValueError(f"no such pose: {missing}")
    before = [existing(p, have, lut) for p in poses]
    after, learnt, hand = [], defaultdict(Counter), set()
    for i, pose in enumerate(poses):
        labels = before[i]
        if name(pose) in edits:
            hand.add(i)
            labels = paint(labels, pose["source"], edits[name(pose)], names)
            at = labels != before[i]
            for w, m in zip(windows(pose["source"], at), labels[at]):
                learnt[w][int(m)] += pose["n"]
        after.append(labels)
    sure = {w: c.most_common(1)[0][0] for w, c in learnt.items() if len(c) == 1}
    for i, pose in enumerate(poses):
        if i in hand or not sure:
            continue
        at = pose["source"] > 0
        new = after[i][at]
        for j, w in enumerate(windows(pose["source"], at)):
            new[j] = sure.get(w, new[j])
        after[i] = after[i].copy()
        after[i][at] = new
    votes, seen, touched = {}, Counter(), set()
    for i, pose in enumerate(poses):
        change = after[i] != before[i]
        weight = pose["n"] * (20 if i in hand else 1)
        rows, mirrored = pose["rows"][0]
        labels, moved = (v[:, ::-1] if mirrored else v for v in (after[i], change))
        front = np.zeros(labels.shape, bool)
        for x, y, flips, raw, _ in rows:
            seen[raw] += pose["n"]
            tile = flip(planes(raw), flips)
            box = slice(y, y + 8), slice(x, x + 8)
            show = (tile > 0) & ~front[box] & (labels[box] >= 0)
            front[box] |= tile > 0
            if (moved[box] & show).any():
                touched.add(raw)
            vote = votes.setdefault(raw, np.zeros((8, 8, len(names))))
            for dy, dx in zip(*np.nonzero(show)):
                at = flip(np.arange(64).reshape(8, 8), flips)[dy, dx]
                vote[at // 8, at % 8, labels[box][dy, dx]] += weight
    result = {}
    for raw in touched:
        tile, old = planes(raw), planes(have[raw])
        new = np.where(votes[raw].any(-1), lut[votes[raw].argmax(-1), tile], old)
        out = pack(np.where(tile > 0, new, 0))
        if out != have[raw]:
            result[raw] = out, seen[raw]
    return result, after


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("t109", type=Path)
    p.add_argument("captures", type=Path, nargs="+", help="pickles of fights")
    p.add_argument("--output", type=Path, required=True, help="private CSV")
    p.add_argument("--only", nargs="*", default=FIGHTERS)
    p.add_argument("--edits", type=Path, default=EDITS)
    a = p.parse_args()
    edits = json.loads(a.edits.read_text())
    result = {}
    for actor, (poses, have) in load(a.t109.read_bytes(), a.captures, a.only).items():
        if actor in edits:
            tiles, _ = repaint(poses, have, specs()[actor], edits[actor])
            result[actor] = tiles
            print(actor, len(edits[actor]), "poses by hand,", len(tiles), "tiles")
    write(a.output, result)
