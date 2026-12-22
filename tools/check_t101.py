"""Verify T99 records and measure T101 on identical T100 source drawings."""

import csv, json
from pathlib import Path
import argparse

import numpy as np

from rebuild_t101 import TILE
from class_table import HEADER, CONTEXT_RECORD, validate_table
from colour_layout import CLASS_TABLE_BASE, CLASS_PREFIX_BASE, T104_SHIFT
from sharded_colour_table import context_prefix_index


def catalogue(data: bytes, *, compact: bool = False) -> dict:
    shift = T104_SHIFT if compact else 0
    if len(data) != 4194304 or sum(data[:-2]) & 65535 != int.from_bytes(
        data[-2:], "little"
    ):
        raise ValueError("invalid ROM size or checksum")
    records = {}
    for k in range(16):
        bank = (16 + k) << 16
        base = bank + CLASS_TABLE_BASE - shift
        magic, count = HEADER.unpack_from(data, base)
        if magic != b"CTB4":
            raise ValueError("expected CTB4")
        blob = data[base : base + 70 + count * CONTEXT_RECORD.size]
        validate_table(blob, compact=compact)
        index = context_prefix_index(blob)
        prefix = bank + CLASS_PREFIX_BASE - shift
        if data[prefix : prefix + len(index)] != index:
            raise ValueError("invalid index")
        for h, raw, ctx, _, out in CONTEXT_RECORD.iter_unpack(blob[6:-64]):
            if h >> 12 != k:
                raise ValueError("wrong shard")
            records[raw, ctx] = out
    return records


def changed(old: dict, new: dict) -> dict:
    if any(new.get(key) != v for key, v in old.items()):
        raise ValueError("prior entry changed")
    if any(k[1] != 255 for k in new.keys() - old.keys()):
        raise ValueError("unexpected selector")
    return {key[0]: new[key] for key in new.keys() - old.keys()}


def measure(blob: bytes, added: dict, palette: np.ndarray) -> tuple[int, int, int]:
    planes = b"".join(
        added.get(raw, old) for _, _, _, raw, old in TILE.iter_unpack(blob)
    )
    pix = np.unpackbits(
        np.frombuffer(planes, "u1").reshape(-1, 4, 1), axis=2
    ).transpose(0, 2, 1) @ [1, 2, 4, 8]
    values = palette[pix[pix != 0]]
    extra = ~np.isin(values, palette[1:4])
    return len(values), int(extra.sum()), int((extra & (values != 0)).sum())


def check(
    before: Path,
    after: Path,
    frames: Path,
    out: Path,
    *,
    compact_before: bool = False,
    compact_after: bool = False
) -> None:
    added = changed(
        catalogue(before.read_bytes(), compact=compact_before),
        catalogue(after.read_bytes(), compact=compact_after),
    )
    pal = json.loads(
        (Path(__file__).resolve().parents[1] / "data/palettes/roster.json").read_text()
    )["fighters"]
    with out.open("w", newline="") as stream:
        w = csv.writer(stream)
        w.writerow(
            "actor mode frame opaque before_extra after_extra before_accent after_accent".split()
        )
        for name, colors in pal.items():
            palette = np.array([int(v, 16) for v in colors])
            folder = frames / name
            cache = {}
            for rec in csv.DictReader(
                (folder / "samples.csv").read_text().splitlines()
            ):
                key = rec["pose"]
                if not key:
                    continue
                if key not in cache:
                    data = (folder / (key + ".bin")).read_bytes()
                    if any(
                        any(
                            (raw[2 * j] | raw[2 * j + 1])
                            != (
                                out[4 * j]
                                | out[4 * j + 1]
                                | out[4 * j + 2]
                                | out[4 * j + 3]
                            )
                            for j in range(8)
                        )
                        for _, _, _, raw, out in TILE.iter_unpack(data)
                    ):
                        continue
                    cache[key] = measure(data, {}, palette), measure(
                        data, added, palette
                    )
                original, updated = cache[key]
                # Snapshots at a tile transfer can contain different 2bpp and
                # latched 4bpp sources. Exclude those and off-screen crops here.
                if original[0] != updated[0] or original != tuple(
                    int(rec[k]) for k in ("visible", "extra", "accent")
                ):
                    continue
                if original[1] > updated[1] or original[2] > updated[2]:
                    raise ValueError("lost pixels")
                w.writerow(
                    [
                        name,
                        rec["mode"],
                        rec["frame"],
                        original[0],
                        original[1],
                        updated[1],
                        original[2],
                        updated[2],
                    ]
                )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("before", "after", "frames", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--compact-before", action="store_true")
    p.add_argument("--compact-after", action="store_true")
    check(**vars(p.parse_args()))
