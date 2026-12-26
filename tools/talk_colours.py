"""Colour the fighters' poses in the talk after the last fight, for T112.

Inputs are private: talk_*.pkl hold {(context, sprite cells): frames}, a cell
being (x, y, flips, 2bpp tile); the label cache is that of round_end_colours.py.
Hand edits are in data/palettes/t112_talk.json, keyed by a hash of the picture.
"""

import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import pickle

from fighter_contexts import T105_CONTEXTS
from pose_colours import draw, specs, vote, write
from rebuild_t105 import plain
from rebuild_t109 import shown
from round_end_colours import known_labels, name, spread

EDITS = Path(__file__).parents[1] / "data/palettes/t112_talk.json"
SKIP = "FELICIA b8a2322601", "LEI-LEI dc328f3991", "KEN 2bbde133da", "ZANGIEF 050927df52"
# (pictures taken while the game was still loading the tiles)


def load(folder: Path) -> dict:
    """Distinct poses per fighter, all facing the same way."""
    actors = {v: k for k, v in T105_CONTEXTS.items()}
    found = defaultdict(dict)
    for path in sorted(folder.glob("talk_*.pkl")):
        for (context, cells), frames in pickle.loads(path.read_bytes()).items():
            actor = actors[context]
            rows = [(*cell, bytes(32)) for cell in cells]
            source, output = draw(rows)
            mirrored = sum(r[2] & 1 for r in rows) * 2 > len(rows)
            if mirrored:
                source, output = source[:, ::-1], output[:, ::-1]
            pose = {"n": 0, "source": source, "output": output, "rows": []}
            if f"{actor} {name(pose)}" in SKIP:
                continue
            pose = found[actor].setdefault((source.shape, source.tobytes()), pose)
            pose["n"] += frames
            pose["rows"].append((rows, mirrored))
    return {a: sorted(p.values(), key=lambda q: -q["n"]) for a, p in found.items()}


def one(job: tuple) -> tuple[str, dict]:
    actor, poses, rom, work = job
    spec, context = specs()[actor], T105_CONTEXTS[actor]
    old, labels = known_labels(work, [], actor, spec)
    have = {}
    for raw in {r[3] for p in poses for rows, _ in p["rows"] for r in rows}:
        out = shown(rom, raw, context)
        if out and out != plain(raw):
            have[raw] = out
    edits = json.loads(EDITS.read_text()).get(actor, {})
    if set(edits) - {name(p) for p in poses}:
        raise ValueError(f"edits for another picture of {actor}")
    out, fixed = spread(poses, old, labels, have, spec, edits)
    return actor, vote(poses, out, [1.0] * len(poses), spec, fixed)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("t111", type=Path)
    p.add_argument("captures", type=Path, help="folder with talk_*.pkl")
    p.add_argument("work", type=Path, help="label cache")
    p.add_argument("output", type=Path, help="private CSV")
    a = p.parse_args()
    rom = a.t111.read_bytes()
    jobs = [(k, v, rom, a.work) for k, v in load(a.captures).items()]
    with ProcessPoolExecutor(4) as pool:
        result = dict(pool.map(one, jobs))
    write(a.output, result)
    print({k: len(v) for k, v in result.items()})
