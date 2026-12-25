"""Colour the fighters' round-end poses (knock-down, win) for T107.

The T105 poses have materials; this spreads them to the poses that were only
seen after a KO and applies the hand edits in data/palettes/t107.json (format as
in t105.json; the key of a pose is a hash of its picture). Inputs are private captures and stay out of the repository:
round-end pickles (kept palette rows, poses per side, counts) and the T105 pose
captures. Labels of the T105 poses are cached in the work folder.
"""

import argparse
import json
import pickle
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha1
from pathlib import Path

import numpy as np
from check_t101 import catalogue
from fighter_contexts import T105_CONTEXTS
from pose_colours import (
    attacks,
    describe,
    draw,
    flip,
    load_poses,
    lookup,
    paint,
    planes,
    smooth,
    solve,
    specs,
    steady,
    vote,
    write,
)

EDITS = Path(__file__).parents[1] / "data/palettes/t107.json"
SAMPLES = 24000


def name(pose: dict) -> str:
    source = pose["source"].astype("u1")
    return sha1(bytes(source.shape) + source.tobytes()).hexdigest()[:10]


def load(rom: bytes, captures: list[Path]) -> dict:
    """Distinct poses per fighter, all facing the same way."""
    names = {v: k for k, v in T105_CONTEXTS.items()}
    actor = {0xE00 + 24 * k: names[rom[0x100E00 + 24 * k + 21]] for k in range(12)}
    found = defaultdict(dict)
    for path in captures:
        kept, poses, counts = pickle.loads(path.read_bytes())
        for side in (0, 1):
            for key, rows in poses[side].items():
                rows = list(rows)
                source, output = draw(rows)
                mirrored = sum(r[2] & 1 for r in rows) * 2 > len(rows)
                if mirrored:
                    source, output = source[:, ::-1], output[:, ::-1]
                pose = found[actor[kept[side]]].setdefault(
                    (source.shape, source.tobytes()),
                    {"n": 0, "source": source, "output": output, "rows": []},
                )
                pose["n"] += counts[side][key]
                pose["rows"].append((rows, mirrored))
    return {
        a: sorted(p.values(), key=lambda pose: -pose["n"]) for a, p in found.items()
    }


def known_labels(work: Path, folders: list[Path], actor: str, spec: dict):
    cache = work / f"lab_{actor}.pkl"
    if not cache.exists():
        poses = load_poses(folders, actor)
        labels, _ = solve(poses, spec)
        known = steady(poses, labels, spec)
        if not spec.get("replace_poses"):
            for i in map(int, [*spec["poses"], *spec["corrections"]]):
                known.setdefault(i, labels[i])
        labels, conf = attacks(poses, known, labels, spec)
        small = [{"n": p["n"], "source": p["source"]} for p in poses]
        cache.write_bytes(pickle.dumps((small, labels, conf)))
    return pickle.loads(cache.read_bytes())[:2]


def existing(pose: dict, have: dict, lut: np.ndarray) -> np.ndarray:
    """Materials that tiles already coloured by T105 imply for a pose."""
    inverse = {}
    for m, row in enumerate(lut):
        for s in (1, 2, 3):
            inverse.setdefault((s, int(row[s])), m)
    base = np.full(pose["source"].shape, -1)
    front = np.zeros(base.shape, bool)
    rows, mirrored = pose["rows"][0]
    for x0, y0, flips, raw, _ in rows:
        tile = flip(planes(raw), flips)
        colours = flip(planes(have[raw]), flips) if raw in have else None
        for dy, dx in zip(*np.nonzero(tile)):
            y, x = y0 + dy, x0 + dx
            if front[y, x]:
                continue
            front[y, x] = True
            if colours is not None:
                at = base.shape[1] - 1 - x if mirrored else x
                key = int(tile[dy, dx]), int(colours[dy, dx])
                base[y, at] = inverse.get(key, -1)
    return base


def spread(new: list, old: list, labels: list, have: dict, spec: dict, edits: dict):
    names = "".join(spec["materials"])
    lut = lookup(spec)
    top = sorted(range(len(old)), key=lambda i: -old[i]["n"])[:140]
    parts = [describe(old[i]["source"]) for i in top]
    x = np.concatenate([p[2] for p in parts])
    y = np.concatenate([labels[i][p[0], p[1]] for i, p in zip(top, parts)])
    mean = x.mean(0)
    axes = np.linalg.eigh(np.cov((x[::4] - mean).T))[1][:, -40:]
    x = (x - mean) @ axes
    if len(x) > SAMPLES:
        x, y = (v[:: len(v) // SAMPLES + 1] for v in (x, y))
    base = [existing(p, have, lut) for p in new]
    described = []
    for pose in new:
        ys, xs, f = describe(pose["source"])
        described.append((ys, xs, (f - mean) @ axes))

    def run(fixed: dict) -> list:
        gx = [x] + [described[i][2] for i in fixed]
        gy = [y] + [v[described[i][:2]] for i, v in fixed.items()]
        gx, gy = np.concatenate(gx), np.concatenate(gy)
        norm = (gx**2).sum(1)
        out = []
        for i, pose in enumerate(new):
            if i in fixed:
                out.append(fixed[i])
                continue
            ys, xs, f = described[i]
            square = (f**2).sum(1)[:, None] + norm - 2 * f @ gx.T
            near = np.argpartition(square, 5, axis=1)[:, :6]
            distance = np.take_along_axis(square, near, 1).clip(0)
            weight = np.exp(-distance / 1.6**2) + 1e-3
            votes = np.zeros((len(ys), len(names)))
            for j in range(6):
                np.add.at(votes, (np.arange(len(ys)), gy[near[:, j]]), weight[:, j] / 2)
            cost = np.zeros((*pose["source"].shape, len(names)))
            cost[ys, xs] -= votes * 1.6
            cost -= 1.2 * (base[i][..., None] == np.arange(len(names)))
            smoothed = smooth(pose["source"], cost)
            out.append(np.where(pose["source"] > 0, smoothed, -1))
        return out

    out = run({})
    fixed = {
        i: paint(out[i], pose["source"], edits[name(pose)], names)
        for i, pose in enumerate(new)
        if name(pose) in edits
    }
    return (run(fixed) if fixed else out), set(fixed)


def one(job: tuple) -> tuple[str, dict]:
    actor, new, rom, work, folders = job
    spec = specs()[actor]
    old, labels = known_labels(work, folders, actor, spec)
    rows = catalogue(rom, compact=True)
    context = T105_CONTEXTS[actor]
    have = {raw: rows.get((raw, context), rows[raw, 255]) for raw, _ in rows}
    edits = json.loads(EDITS.read_text()).get(actor, {})
    out, fixed = spread(new, old, labels, have, spec, edits)
    return actor, vote(new, out, [1.0] * len(new), spec, fixed)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("t106", type=Path)
    p.add_argument("round_ends", type=Path, help="folder with ko_*.pkl")
    p.add_argument("work", type=Path, help="label cache")
    p.add_argument("output", type=Path, help="private CSV")
    p.add_argument("t105_captures", type=Path, nargs="*")
    a = p.parse_args()
    data = a.t106.read_bytes()
    found = load(data, sorted(a.round_ends.glob("ko_*.pkl")))
    jobs = [(k, v, data, a.work, a.t105_captures) for k, v in found.items()]
    with ProcessPoolExecutor(4) as pool:
        result = dict(pool.map(one, jobs))
    write(a.output, result)
    print({k: len(v) for k, v in result.items()})
