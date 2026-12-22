"""Compare dense, contact or legacy observations on both sides of a fight."""

import argparse, csv
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
from collections import Counter
from rebuild_t101 import TILE


@lru_cache(maxsize=4096)
def source(folder: Path, key: str) -> tuple:
    data = (folder / (key + ".bin")).read_bytes()
    if sha256(data).hexdigest() != key:
        raise ValueError("observation digest")
    return tuple((x, y, f, raw) for x, y, f, raw, _ in TILE.iter_unpack(data))


def samples(folder: Path) -> dict:
    records = {}
    for r in csv.DictReader((folder / "samples.csv").read_text().splitlines()):
        k = r["mode"], int(r["frame"])
        if k in records:
            raise ValueError("duplicate sample")
        records[k] = r
    return records


FIELDS = "attempts old_valid old_base old_weak new_valid new_base new_weak matched restored improved decreased".split()


def compare(before: Path, after: Path) -> Counter:
    a, b = samples(before), samples(after)
    if a.keys() != b.keys():
        raise ValueError("different replay inputs")
    counts = Counter()
    for k, old in a.items():
        if k[0] == "intro":
            continue
        counts["attempts"] += 1
        new = b[k]
        for prefix, r in [("old", old), ("new", new)]:
            if not r["pose"]:
                continue
            counts[prefix + "_valid"] += 1
            counts[prefix + "_base"] += int(r["extra"]) == 0
            counts[prefix + "_weak"] += int(r["accent"]) * 10 < int(r["visible"])
        if not old["pose"] or not new["pose"]:
            continue
        if source(before, old["pose"]) != source(after, new["pose"]):
            continue
        if old["visible"] != new["visible"]:
            continue
        counts["matched"] += 1
        counts["restored"] += not int(old["extra"]) and int(new["extra"]) > 0
        counts["improved"] += int(old["accent"]) < int(new["accent"])
        counts["decreased"] += int(old["accent"]) > int(new["accent"])
    return counts


def audit(before: Path, after: Path, out: Path) -> None:
    with out.open("w", newline="") as stream:
        w = csv.writer(stream)
        w.writerow(["side", "route", *FIELDS])
        for side in ("player", "opponent"):
            total = Counter()
            routes = sorted(p.name for p in (before / side).iterdir() if p.is_dir())
            if len(routes) != 12 or set(routes) != {
                p.name for p in (after / side).iterdir() if p.is_dir()
            }:
                raise ValueError("incomplete roster")
            for n in routes:
                result = compare(before / side / n, after / side / n)
                total.update(result)
                w.writerow([side, n, *[result[f] for f in FIELDS]])
            w.writerow([side, "TOTAL", *[total[f] for f in FIELDS]])
            print(side, *[total[f] for f in FIELDS])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("before", "after", "output"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    audit(a.before, a.after, a.output)
