"""Fit single-use scenery tiles to spare T90 palette entries."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

from rebuild_t87 import TRACK, decode_map
from rebuild_t88 import cells, margins
from rebuild_t90 import colour_table
from saturn_stages import reference_image, stage_files
from stage_backgrounds import (
    BLOCK,
    DESCRIPTORS,
    EXTRA_BANK,
    FIRST_TILE,
    MARGIN_BANK,
    MARGIN_STRIDE,
    MATERIALS,
    PALETTE_BYTES,
    STAGE_BANK,
    TILE_DATA,
    encode_tile,
    margin_tiles,
    registered_sample,
    word,
)

T90 = "b21d3b9cf826dea1247459cc1d586deb5653f9be6dad544bfae7fed665697d93"


def scenery(n: int, reference: Image.Image) -> tuple:
    target, active = margins(n, reference)
    groups = [
        json.loads(MATERIALS.with_name(name + ".json").read_text())[n]
        for name in ("details", "spectators", "scenery-insets", "scenery-edges")
    ]
    for region in groups[-1]:
        if not region.get("refit_background"):
            continue
        x, y, r, b = region["ws"]
        sample = np.asarray(registered_sample(reference, {}, region, 288, 208))
        valid = sample[..., 3] > 0
        for group in groups:
            for other in group:
                if other is region:
                    continue
                i, j, k, l = other["ws"]
                if i < r and j < b and k > x and l > y:
                    valid[max(j - y, 0) : l - y, max(i - x, 0) : k - x] = False
        if (active[y:b, x:r] & valid).any():
            raise ValueError("overlapping samples")
        active[y:b, x:r] |= valid
        target[y:b, x:r][valid] = sample[valid, :3]
    return target, active


def costs(
    before: np.ndarray, goal: np.ndarray, active: np.ndarray, pool: np.ndarray
) -> np.ndarray:
    """A changed pixel must be owned by this sample and strictly closer."""
    rgb = np.stack([(pool >> i) & 15 for i in (8, 4, 0)], axis=-1).astype(np.int16) * 17
    old = np.abs(before - goal).sum(-1)
    error = np.abs(goal[..., None, :] - rgb).sum(-1)
    same = (before[..., None, :] == rgb).all(-1)
    return np.where(
        same | (active[..., None] & (error < old[..., None])), error, 100000
    )


def choose(
    cost: np.ndarray, prior: np.ndarray, required: list, limit: int = 11
) -> list:
    """Seed with protected colours. Try common best-fit sets and fill spare slots."""
    allowed = prior > cost.min(-1).sum(-1)
    if not allowed.any() or len(required) == limit:
        return required.copy()
    data = cost[allowed]
    baseline = prior[allowed]
    choices = data.argmin(-1)
    counts = np.bincount(choices.ravel(), minlength=cost.shape[-1])
    popular = list(map(int, np.argsort(-counts, kind="stable")))
    best = required.copy()
    gain = 0
    for sample in choices:
        seed = list(
            dict.fromkeys(
                required
                + sorted(set(map(int, sample)), key=lambda i: (-counts[i], i))
                + popular
            )
        )[:limit]
        score = int(np.maximum(0, baseline - data[:, :, seed].min(-1).sum(-1)).sum())
        if score > gain:
            best, gain = seed, score
    return best


def fit(
    rom: bytearray,
    n: int,
    address: int,
    offset: int,
    before: np.ndarray,
    target: np.ndarray,
    active: np.ndarray,
) -> None:
    mapped = np.ndarray((26, 36), "<u2", rom, offset, strides=(128, 2))
    slots = mapped & 511
    unique = np.bincount(slots.ravel())[slots] == 1
    selected = unique & cells(active).any((2, 3))
    current = cells(before)[selected].reshape(-1, 64, 3)
    goal = cells(target)[selected].reshape(-1, 64, 3)
    prior = np.abs(current - goal).sum((1, 2))
    lut = word(rom, address + PALETTE_BYTES + 2)
    pool = np.unique(np.frombuffer(rom, "<u2", 64, address + lut))
    cost = costs(current, goal, cells(active)[selected].reshape(-1, 64), pool)
    rows = np.full((4, 11), -1, dtype=int)
    patterns = {}
    # T90 packed each row in ascending RGB444 order, without gaps.
    # Preserve these indices for the tiles that still use them.
    for j in range(4):
        users = ((mapped >> 9) & 15) == 4 + j
        rgb = cells(before)[users].astype(int) // 17
        required = np.searchsorted(pool, np.unique(rgb @ [256, 16, 1])).tolist()
        selected_colours = choose(cost, prior, required)
        if not selected_colours:
            continue
        rows[j, : len(selected_colours)] = pool[selected_colours]
        error = cost[:, :, selected_colours]
        loss = error.min(-1).sum(-1)
        indices = error.argmin(-1)
        for i in np.flatnonzero(loss < prior):
            patterns[i] = (j, encode_tile(indices[i].reshape(8, 8) + 5))
            prior[i] = loss[i]
    start = MARGIN_BANK + n * MARGIN_STRIDE
    end = start + len(margin_tiles(rom, n))
    tile = address + TILE_DATA
    for i, cell in enumerate(zip(*np.nonzero(selected))):
        if i not in patterns:
            continue
        j, data = patterns[i]
        slot = int(slots[cell])
        pos = (end if slot < FIRST_TILE else tile) + 32 * (slot - FIRST_TILE)
        rom[pos : pos + 32] = data
        mapped[cell] = 0x2000 | ((4 + j) << 9) | slot
    rom[end : end + 20] = rom[tile : tile + 20]
    p = EXTRA_BANK + 4096 * n
    rom[p : p + 4096] = colour_table(rom, address, rows)


def rebuild(
    base: bytes, track: Path, out: Path, *, fitter=fit, expected=T90, pair="T90-T92"
) -> bytes:
    if hashlib.sha256(base).hexdigest() != expected:
        raise ValueError(f"expected {pair.split('-')[0]}")
    with track.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != TRACK:
            raise ValueError("incorrect Saturn track")
    out.mkdir()
    sources = stage_files(track)
    rom = bytearray(base)
    report = {}
    for n in range(8):
        address = (STAGE_BANK << 16) + n * BLOCK
        offset = 0x3D0000 + word(
            base, 0x340003 + word(base, 0x200000 + DESCRIPTORS + 2 * n)
        )
        before = decode_map(base, address, offset)
        target, active = scenery(n, reference_image(sources[n], n))
        fitter(rom, n, address, offset, before, target, active)
        after = decode_map(rom, address, offset)
        diff = (before != after).any(-1)
        gain = np.abs(before - target).sum(-1) - np.abs(after - target).sum(-1)
        if (diff & (~active | (gain <= 0))).any():
            raise ValueError(f"unapproved changes ST{n:02}")
        for light in range(16):
            old = decode_map(base, address, offset, light=light)
            new = decode_map(rom, address, offset, light=light)
            if ((old != new).any(-1) & ~diff).any():
                raise ValueError(f"unexpected ST{n:02} changes at level {light}")
        name = f"ST{n:02}"
        report[name] = dict(improved=int(diff.sum()), gain=int(gain.sum()))
        print(name, report[name], flush=True)
        Image.fromarray(np.hstack((before, after))).save(out / f"{name}-{pair}.png")
    rom[-2:] = (sum(rom[:-2]) & 65535).to_bytes(2, "little")
    (out / "improvements.json").write_text(json.dumps(report, indent=2) + "\n")
    return bytes(rom)


def main(fitter=fit, expected=T90, pair="T90-T92", description=__doc__) -> None:
    parser = argparse.ArgumentParser(description=description)
    for name in ("base", "track", "out"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--lcd-probe", type=Path)
    args = parser.parse_args()
    base = args.base.read_bytes()
    result = rebuild(
        base, args.track, args.out, fitter=fitter, expected=expected, pair=pair
    )
    if args.lcd_probe:
        from stage_lcd import compare_boot, verify

        probe = args.lcd_probe.resolve()
        verify(probe, args.out, result, base, pair_name=pair)
        compare_boot(probe, base, result, args.out)
    (args.out / (pair.split("-")[1] + ".ws")).write_bytes(result)
    print(hashlib.sha256(result).hexdigest())


if __name__ == "__main__":
    main()
