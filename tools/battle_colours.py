"""Colour the attack and hit poses that the colour tables miss, for T109.

Inputs are private and stay out of the repository: gap_*.pkl files, each a dict
{(fighter number in the game's order, ((x, y, flips, 2bpp tile), ...)): [frames, ...]}
of every pose with a tile that no table holds, and the label cache of
round_end_colours.py. Hand edits are in data/palettes/t109.json, keyed by a hash
of the pose as in t107.json. The output CSV has the wanted tiles of each fighter
and the number of frames that showed them.
"""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import pickle

from check_t101 import catalogue
from fighter_contexts import T105_CONTEXTS
from pose_colours import draw, specs, vote, write
from portrait_colours import FIGHTERS
from rebuild_t108 import second_table
from round_end_colours import known_labels, name, spread

EDITS = Path(__file__).parents[1] / "data/palettes/t109.json"


def load(captures: list[Path]) -> tuple[dict, dict]:
    """Distinct pictures per fighter, facing one way, and frames per tile."""
    found, seen = defaultdict(dict), defaultdict(Counter)
    for path in captures:
        for (k, cells), (frames, *_) in pickle.loads(path.read_bytes()).items():
            actor = FIGHTERS[k]
            for raw in {c[3] for c in cells}:
                seen[actor][raw] += frames
            rows = [(*c, bytes(32)) for c in cells]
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
    return poses, seen


def useful(poses: list, have: dict, enough: int = 3) -> list:
    """The most frequent poses that show every missing tile a few times."""
    count, kept = Counter(), []
    for pose in poses:
        raws = {r[3] for r in pose["rows"][0][0]} - have.keys() - {bytes(16)}
        if any(count[r] < enough for r in raws):
            count.update(raws)
            kept.append(pose)
    return kept


def one(job: tuple) -> tuple:
    actor, new, work, have = job
    spec = specs()[actor]
    old, labels = known_labels(work, [], actor, spec)
    edits = json.loads(EDITS.read_text()).get(actor, {}) if EDITS.exists() else {}
    if missing := set(edits) - {name(p) for p in new}:
        raise ValueError(f"no such pose of {actor}: {missing}")
    out, fixed = spread(new, old, labels, have, spec, edits)
    return actor, vote(new, out, [1.0] * len(new), spec, fixed), out


def tables(rom: bytes) -> dict:
    """What the ROM shows for a tile, by fighter."""
    rows = {**second_table(rom), **catalogue(rom, compact=True)}
    result = {a: {} for a in FIGHTERS}
    for (raw, context), out in rows.items():
        for a in FIGHTERS:
            if context == T105_CONTEXTS[a]:
                result[a][raw] = out
            elif context == 255:
                result[a].setdefault(raw, out)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("t108", type=Path)
    p.add_argument("captures", type=Path, help="folder with gap_*.pkl")
    p.add_argument("work", type=Path, help="label cache")
    p.add_argument("output", type=Path, help="private CSV")
    p.add_argument("--only", nargs="*", default=FIGHTERS)
    p.add_argument("--labels", type=Path, help="private pickle for a look")
    a = p.parse_args()
    have = tables(a.t108.read_bytes())
    poses, seen = load(sorted(a.captures.glob("gap_*.pkl")))
    poses = {f: useful(poses[f], have[f]) for f in a.only if f in poses}
    print({f: len(v) for f, v in poses.items()}, flush=True)
    jobs = [(f, v, a.work, have[f]) for f, v in poses.items()]
    with ProcessPoolExecutor(4) as pool:
        done = list(pool.map(one, jobs))
    result = {
        actor: {
            raw: (out, seen[actor][raw])
            for raw, (out, _) in tiles.items()
            if raw not in have[actor]
        }
        for actor, tiles, _ in done
    }
    write(a.output, result)
    if a.labels:
        a.labels.write_bytes(pickle.dumps([(k, poses[k], o) for k, _, o in done]))
    print({k: (len(poses[k]), len(v)) for k, v in result.items()})
