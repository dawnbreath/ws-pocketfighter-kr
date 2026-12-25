"""Colour the small loser of the winner screen for T108.

Inputs are private: loser_<fighter>.pkl holds the sprite cells (x, y, flips,
2bpp tile) of one still, and the label cache is that of round_end_colours.py.
Hand edits are in data/palettes/t108.json under "losers".
"""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import pickle

from check_t101 import catalogue
from fighter_contexts import T105_CONTEXTS
from pose_colours import draw, specs, vote, write
from portrait_colours import DATA, FIGHTERS
from round_end_colours import known_labels, name, spread


def one(job: tuple) -> tuple[str, dict]:
    actor, folder, work, rows = job
    cells = pickle.loads((folder / f"loser_{actor}.pkl").read_bytes())
    cells = [(x, y, flips, raw, bytes(32)) for x, y, flips, raw in cells]
    source, output = draw(cells)
    pose = {"n": 1, "source": source, "output": output, "rows": [(cells, False)]}
    spec = specs()[actor]
    old, labels = known_labels(work, [], actor, spec)
    context = T105_CONTEXTS[actor]
    have = {}
    for raw, _ in rows:
        if out := rows.get((raw, context)) or rows.get((raw, 255)):
            have[raw] = out
    edits = json.loads(DATA.read_text())["losers"].get(actor, {})
    out, fixed = spread([pose], old, labels, have, spec, edits)
    if set(edits) - {name(pose)}:
        raise ValueError(f"edits for another picture of {actor}")
    return actor, vote([pose], out, [1.0], spec, fixed)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("t107", type=Path)
    p.add_argument("dumps", type=Path)
    p.add_argument("work", type=Path, help="label cache")
    p.add_argument("output", type=Path, help="private CSV")
    a = p.parse_args()
    rows = catalogue(a.t107.read_bytes(), compact=True)
    jobs = [(f, a.dumps, a.work, rows) for f in FIGHTERS]
    with ProcessPoolExecutor(4) as pool:
        result = dict(pool.map(one, jobs))
    write(a.output, result)
    print({k: len(v) for k, v in result.items()})
