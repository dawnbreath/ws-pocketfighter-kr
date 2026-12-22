"""Spread hand-labelled material colours from key poses to every captured pose.

data/palettes/t105.json names each fighter's materials, sixteen colours and
polygons drawn on key poses ("R 2,16 12,24 12" = material, points, optional
source shades; two points are a rectangle). The captures stay private.
"""

from collections import Counter, defaultdict
import csv
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw

DATA = Path(__file__).resolve().parents[1] / "data/palettes/t105.json"
TILE = struct.Struct("<BBB16s32s")
RADIUS = 6


def planes(raw: bytes) -> np.ndarray:
    n = len(raw) // 8
    bits = np.unpackbits(np.frombuffer(raw, "u1").reshape(8, n, 1), axis=2)
    return (bits * (1 << np.arange(n))[:, None]).sum(1).astype("u1")


def pack(tile: np.ndarray, depth: int = 4) -> bytes:
    return bytes(
        int(np.packbits((row >> b) & 1)[0]) for row in tile for b in range(depth)
    )


def flip(tile: np.ndarray, flags: int) -> np.ndarray:
    return tile[:: -1 if flags & 2 else 1, :: -1 if flags & 1 else 1]


def draw(rows: list) -> tuple[np.ndarray, np.ndarray]:
    """Compose 2bpp source shades and 4bpp output; the first sprite is in front."""
    h, w = max(r[1] for r in rows) + 8, max(r[0] for r in rows) + 8
    source, output = np.zeros((2, h, w), "u1")
    for x, y, f, raw, out in rows:
        s, o = flip(planes(raw), f), flip(planes(out), f)
        m = (s > 0) & (source[y : y + 8, x : x + 8] == 0)
        source[y : y + 8, x : x + 8][m] = s[m]
        output[y : y + 8, x : x + 8][m] = o[m]
    return source, output


def read_folder(folders: list[Path]) -> list:
    count, path = Counter(), {}
    for folder in folders:
        with (folder / "samples.csv").open() as stream:
            for r in csv.DictReader(stream):
                if r["pose"] and not r["mode"].startswith("intro"):
                    count[r["pose"]] += 1
                    path.setdefault(r["pose"], folder / (r["pose"] + ".bin"))
    return [
        (k, n, list(TILE.iter_unpack(path[k].read_bytes())))
        for k, n in count.most_common()
    ]


def load_poses(captures: list[Path], actor: str) -> list[dict]:
    """Merge both sides, normalized to face right, most frequent first."""
    groups = [[c / "player" / actor for c in captures]]
    for d in sorted((captures[0] / "opponent").glob("*__" + actor)):
        groups.append([c / "opponent" / d.name for c in captures])
    poses = {}
    for group in groups:
        for key, n, rows in read_folder(group):
            source, output = draw(rows)
            mirrored = sum(r[2] & 1 for r in rows) * 2 > len(rows)
            if mirrored:
                source, output = source[:, ::-1], output[:, ::-1]
            p = poses.setdefault(
                (source.shape, source.tobytes()),
                dict(n=0, key=key, source=source, output=output, rows=[]),
            )
            p["n"] += n
            p["rows"].append((rows, mirrored))
    return sorted(poses.values(), key=lambda p: (-p["n"], p["key"]))


def region(shape: tuple, points: list[str]) -> np.ndarray:
    im = Image.new("1", shape[::-1])
    p = [tuple(map(int, q.split(","))) for q in points]
    pen = ImageDraw.Draw(im)
    pen.rectangle(p, 1) if len(p) == 2 else pen.polygon(p, 1)
    return np.array(im)


def paint(labels: np.ndarray, source: np.ndarray, edits: list, names: str):
    labels = labels.copy()
    for edit in edits:
        name, *points = edit.split()
        shades = points.pop() if "," not in points[-1] else "123"
        mask = region(source.shape, points) & np.isin(source, [int(c) for c in shades])
        labels[mask & (source > 0)] = names.index(name)
    return labels


def describe(source: np.ndarray):
    r = RADIUS
    view = np.lib.stride_tricks.sliding_window_view(
        np.pad(source, r), (2 * r + 1, 2 * r + 1)
    )
    ys, xs = np.nonzero(source)
    g = np.exp(-(np.arange(-r, r + 1) ** 2) / (2 * 3.2**2))
    v, w = view[ys, xs], np.outer(g, g)
    parts = [((v == c) * w).reshape(len(ys), -1) for c in (1, 2, 3, 0)]
    return ys, xs, np.concatenate(parts, 1).astype("f4")


def smooth(source: np.ndarray, cost: np.ndarray, rounds: int = 25) -> np.ndarray:
    """Min-sum smoothing; colour borders are cheap where the drawing has edges."""

    def weight(a, b):
        w = np.where(a == b, np.where(a == 3, 0.45, 1.0), 0.35)
        return np.where((a > 0) & (b > 0), w, 0)[..., None]

    def send(b, w):
        m = np.minimum(b, b.min(-1, keepdims=True) + w)
        return m - m.min(-1, keepdims=True)

    across = weight(source[:, :-1], source[:, 1:])
    down = weight(source[:-1], source[1:])
    m = np.zeros((4, *cost.shape))
    for _ in range(rounds):
        t, n = cost + m.sum(0), np.zeros_like(m)
        n[0, :, 1:] = send(t[:, :-1] - m[1, :, :-1], across)
        n[1, :, :-1] = send(t[:, 1:] - m[0, :, 1:], across)
        n[2, 1:] = send(t[:-1] - m[3, :-1], down)
        n[3, :-1] = send(t[1:] - m[2, 1:], down)
        m = 0.5 * m + 0.5 * n
    return (cost + m.sum(0)).argmin(-1)


def solve(poses: list[dict], spec: dict) -> tuple[list[np.ndarray], list[float]]:
    """Two rounds: key poses teach all poses, then corrected poses teach them."""
    names = "".join(spec["materials"])
    old = np.array([names.find(c) for c in spec["t104"]])
    base = []
    for p in poses:
        b = np.where(p["source"] > 0, old[p["output"]], -1)
        for index, y, name in spec["lower"]:
            m = p["output"] == index
            m[: int(y * len(b))] = False
            b[m & (p["source"] > 0)] = names.index(name)
        for name, shades in spec["doubt"]:
            shade = np.isin(p["source"], [int(c) for c in shades])
            b[(b == names.index(name)) & shade] = -1
        base.append(b)

    def onehot(labels):
        return (labels[..., None] == np.arange(len(names))).astype("f8")

    features = [describe(p["source"]) for p in poses]

    def spread(known: dict):
        x = np.concatenate([features[i][2] for i in known])
        y = np.concatenate([known[i][features[i][0], features[i][1]] for i in known])
        mean = x.mean(0)
        axes = np.linalg.eigh(np.cov((x[::4] - mean).T))[1][:, -40:]
        x = (x - mean) @ axes
        norm = (x**2).sum(1)
        out, confidence = [], []
        for i, p in enumerate(poses):
            if i in known:
                out.append(known[i])
                confidence.append(1.0)
                continue
            ys, xs, f = features[i]
            f = (f - mean) @ axes
            squared = (f**2).sum(1)[:, None] + norm - 2 * f @ x.T
            near = np.argpartition(squared, 5, axis=1)[:, :6]
            squared = np.take_along_axis(squared, near, 1)
            order = np.argsort(squared, axis=1, kind="stable")
            near = np.take_along_axis(near, order, 1)
            squared = np.take_along_axis(squared, order, 1).clip(0)
            w = np.exp(-squared / 1.3**2)
            votes = np.zeros((len(ys), len(names)))
            for j in range(6):
                votes[np.arange(len(ys)), y[near[:, j]]] += w[:, j] / 2
            cost = -spec["trust"] * onehot(base[i])
            cost[ys, xs] -= votes * 1.6
            out.append(np.where(p["source"] > 0, smooth(p["source"], cost), -1))
            confidence.append(float(w[:, 0].mean()))
        return out, confidence

    known = {}
    for key, edits in spec["poses"].items():
        p, i = poses[int(key)], int(key)
        first = smooth(p["source"], -0.6 * onehot(base[i]))
        first = np.where(p["source"] > 0, first, -1)
        known[i] = paint(first, p["source"], edits, names)
    out, confidence = spread(known)
    if spec["corrections"]:
        for key, edits in spec["corrections"].items():
            i = int(key)
            known[i] = paint(out[i], poses[i]["source"], edits, names)
        out, confidence = spread(known)
    return out, confidence


def lookup(spec: dict) -> np.ndarray:
    return np.array([[0, *v] for v in spec["materials"].values()])


def vote(poses: list[dict], labels: list, confidence: list, spec: dict) -> dict:
    """One 4bpp output per source tile: {raw: (output, frames seen)}."""
    lut = lookup(spec)
    k = len(lut)
    votes, frames = defaultdict(lambda: np.zeros((8, 8, k))), Counter()
    keys = set(spec["poses"]) | set(spec["corrections"])
    for i, p in enumerate(poses):
        w = np.sqrt(p["n"]) * (4 if str(i) in keys else 0.3 + confidence[i])
        width = labels[i].shape[1]
        for rows, mirrored in p["rows"]:
            front = np.zeros(labels[i].shape, bool)
            for x, y, f, raw, _ in rows:
                frames[raw] += p["n"]
                total = votes[raw]
                yy, xx = np.nonzero(flip(planes(raw), f))
                seen = front[y + yy, x + xx]
                front[y + yy, x + xx] = True
                yy, xx = yy[~seen], xx[~seen]
                column = width - 1 - x - xx if mirrored else x + xx
                ty, tx = 7 - yy if f & 2 else yy, 7 - xx if f & 1 else xx
                np.add.at(total, (ty, tx, labels[i][y + yy, column]), w)
    result = {}
    for raw, v in votes.items():
        total = v.sum((0, 1))
        if not total.any():
            continue
        t = planes(raw)
        best = np.where(v.any(-1), v.argmax(-1), -1)
        while (hidden := (best < 0) & (t > 0)).any():
            near = np.pad(best[..., None] == np.arange(k), ((1, 1), (1, 1), (0, 0)))
            c = near[:-2, 1:-1] * 1.0 + near[2:, 1:-1] + near[1:-1, :-2]
            c += near[1:-1, 2:]
            fill = hidden & c.any(-1)
            if not fill.any():
                fill, c = hidden, np.broadcast_to(total, c.shape)
            best = np.where(fill, c.argmax(-1), best)
        out = np.where(t > 0, lut[np.maximum(best, 0), t], 0).astype("u1")
        result[raw] = pack(out), frames[raw]
    return result


def run(job: tuple) -> tuple[str, dict]:
    captures, actor, spec = job
    poses = load_poses(captures, actor)
    return actor, vote(poses, *solve(poses, spec), spec)


def specs() -> dict:
    return json.loads(DATA.read_text())["fighters"]


def colours(captures: list[Path], workers: int = 4) -> dict[str, dict]:
    jobs = [(captures, a, s) for a, s in specs().items()]
    with ProcessPoolExecutor(workers) as pool:
        return dict(pool.map(run, jobs))


def write(path: Path, result: dict) -> None:
    rows = [
        f"{a},{raw.hex()},{out.hex()},{n}"
        for a, tiles in result.items()
        for raw, (out, n) in sorted(tiles.items())
    ]
    path.write_text("\n".join(["actor,raw,output,frames", *rows]) + "\n")


def read(path: Path) -> dict[str, dict]:
    result = defaultdict(dict)
    with path.open() as stream:
        for r in csv.DictReader(stream):
            value = bytes.fromhex(r["output"]), int(r["frames"])
            result[r["actor"]][bytes.fromhex(r["raw"])] = value
    return dict(result)


if __name__ == "__main__":
    # OUTPUT.csv CAPTURE... ; OMP_NUM_THREADS=1 keeps the four workers independent.
    write(Path(sys.argv[1]), colours([Path(p) for p in sys.argv[2:]]))
