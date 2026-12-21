"""Refine T87 margins using only existing upload space. Requires the T87 ROM and Saturn track."""

import argparse
import hashlib
import json
from pathlib import Path
import struct

import numpy as np
from PIL import Image

from rebuild_t87 import TRACK, decode_map
from saturn_stages import reference_image, stage_files
from stage_backgrounds import (
    BLOCK,
    DESCRIPTORS,
    FIRST_TILE,
    MATERIALS,
    PALETTE_BYTES,
    STAGE_BANK,
    TILE_DATA,
    fit_patterns,
    registered_sample,
    split_shared_tiles,
    word,
)

T87 = "c977ca111a4cee047ff99a97d2a4a009fa3b0945cc292ba158177def33a35687"


def cells(pixels: np.ndarray) -> np.ndarray:
    """Return the 26 x 36 array of screen-oriented cells."""
    return pixels.reshape(26, 8, 36, 8, *pixels.shape[2:]).swapaxes(1, 2)


def reuse_patterns(
    mapped: np.ndarray,
    patterns: np.ndarray,
    palettes: np.ndarray,
    target: np.ndarray,
    active: np.ndarray,
) -> np.ndarray:
    """Search the immutable upload for exact duplicates and strict improvements."""
    # An entry encodes the flip, palette and tile number independently.
    variants = np.stack(
        [patterns[:, ::dy, ::dx] for dy, dx in ((1, 1), (1, -1), (-1, 1), (-1, -1))]
    )
    entries = np.arange(FIRST_TILE, FIRST_TILE + len(patterns))
    codes = (
        (
            0x2000
            | entries[:, None, None]
            | (np.arange(4)[:, None] << 14)
            | (np.arange(4) << 9)
        )
        .astype("<u2")
        .ravel()
    )
    indices = (
        variants.transpose(1, 0, 2, 3)[:, :, None] + 16 * np.arange(4)[:, None, None]
    )
    indices = indices.reshape(-1, 64).astype("u1")
    rgb = palettes.reshape(64, 3).astype(np.int16) * 17
    shown = variants[mapped >> 14, (mapped & 511) - FIRST_TILE]
    current = (
        palettes[((mapped >> 9) & 3)[..., None, None], shown].astype(np.int16) * 17
    )

    # The first representation of each image uses the lowest tile number.
    # Equal RGB444 colours also generate identical dim and flash tables.
    canonical = {}
    for code, tile in zip(codes, indices):
        canonical.setdefault(rgb[tile].tobytes(), code)
    for y, x in np.ndindex(mapped.shape):
        mapped[y, x] = canonical[current[y, x].reshape(64, 3).tobytes()]

    for y, x in np.argwhere(active.any(axis=(2, 3))):
        before = current[y, x].reshape(64, 3)
        goal = target[y, x].reshape(64, 3)
        error = np.abs(rgb - goal[:, None]).sum(axis=-1)
        prior = np.abs(before - goal).sum(axis=-1)
        different = (rgb != before[:, None]).any(axis=-1)
        invalid = different & (~active[y, x].reshape(64, 1) | (error >= prior[:, None]))
        error[invalid] = 1 << 20
        cost = error[np.arange(64), indices].sum(axis=1)
        best = cost.argmin()
        if cost[best] < prior.sum():
            mapped[y, x] = codes[best]
    return variants[mapped >> 14, (mapped & 511) - FIRST_TILE]


def refine(
    mapped: np.ndarray,
    packed: bytearray,
    palettes: np.ndarray,
    target: np.ndarray,
    active: np.ndarray,
) -> None:
    planes = np.frombuffer(packed, "u1").reshape(-1, 8, 4, 1)
    bits = np.unpackbits(planes, axis=-1)
    patterns = (bits * np.array([1, 2, 4, 8])[:, None]).sum(axis=2).astype("u1")
    if not patterns.all():
        raise ValueError("expected opaque T87 patterns")
    shown = reuse_patterns(mapped, patterns, palettes, target, active)
    split_shared_tiles(
        mapped, shown, palettes, packed, target, active, len(patterns), strict=True
    )
    fit_patterns(mapped, shown, palettes, packed, target, active, strict=True)
    fit_patterns(
        mapped, shown, palettes, packed, target, active, strict=True, pairs=True
    )


def margins(number: int, reference: Image.Image) -> tuple[np.ndarray, np.ndarray]:
    groups = [
        json.loads(MATERIALS.with_name(name + ".json").read_text())[number]
        for name in ("details", "spectators", "scenery-insets", "scenery-edges")
    ]
    target = np.zeros((208, 288, 3), dtype=np.int16)
    active = np.zeros(target.shape[:2], dtype=bool)
    fixed = [item for group in groups[:-1] for item in group]
    for region in groups[-1]:
        if not (region.get("fit_shared") or "seed_pad_bottom" in region):
            continue
        x, y, end_x, end_y = region["ws"]
        sample = np.asarray(registered_sample(reference, {}, region, 288, 208))
        valid = sample[..., 3] > 0
        # Use the same layer ownership as T87's margin comparison.
        earlier = [
            item for item in groups[-1] if item.get("layer", 0) < region.get("layer", 0)
        ]
        for other in fixed + earlier:
            a, b, c, d = other["ws"]
            if a < end_x and b < end_y and c > x and d > y:
                valid[max(0, b - y) : d - y, max(0, a - x) : c - x] = False
        if (active[y:end_y, x:end_x] & valid).any():
            raise ValueError("overlapping margin targets")
        target[y:end_y, x:end_x][valid] = sample[valid, :3]
        active[y:end_y, x:end_x] |= valid
    return target, active


def rebuild(base: bytes, track: Path, out: Path) -> bytes:
    if hashlib.sha256(base).hexdigest() != T87:
        raise ValueError("expected the paired T87 cartridge")
    with track.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != TRACK:
            raise ValueError("incorrect Saturn data track")
    sources = stage_files(track)
    out.mkdir()
    rom = bytearray(base)
    report = {}
    for number in range(8):
        address = (STAGE_BANK << 16) + number * BLOCK
        desc = 0x340000 + word(base, 0x200000 + DESCRIPTORS + number * 2)
        offset = 0x3D0000 + word(base, desc + 3)
        before = decode_map(base, address, offset)
        mapped = np.ndarray((26, 36), "<u2", rom, offset, strides=(128, 2))
        words, lut = struct.unpack_from("<HH", rom, address + PALETTE_BYTES)
        palette = np.frombuffer(rom, "<u2", 64, address + lut).reshape(4, 16)
        palettes = np.stack([(palette >> i) & 15 for i in (8, 4, 0)], axis=-1).astype(
            np.int16
        )
        start = address + TILE_DATA
        packed = rom[start : start + 2 * words]
        target, active = margins(number, reference_image(sources[number], number))
        previous = before
        # Stop once no new tile is freed for another strict improvement.
        for _ in range(4):
            saved = mapped.copy(), packed.copy()
            refine(mapped, packed, palettes, cells(target), cells(active))
            if len(packed) != 2 * words:
                raise ValueError("changed upload length")
            rom[start : start + len(packed)] = packed
            after = decode_map(rom, address, offset)
            if np.array_equal(previous, after):
                mapped[:], packed = saved
                rom[start : start + len(packed)] = packed
                break
            previous = after
        after = decode_map(rom, address, offset)
        changed = (before != after).any(axis=-1)
        gain = np.abs(before - target).sum(axis=-1) - np.abs(after - target).sum(
            axis=-1
        )
        if (changed & (~active | (gain <= 0))).any():
            raise ValueError(f"ST{number:02} unexpected colour change")
        name = f"ST{number:02}"
        Image.fromarray(np.hstack((before, after))).save(out / f"{name}-T87-T88.png")
        report[name] = dict(improved=int(changed.sum()), gain=int(gain.sum()))
        print(name, report[name], flush=True)
    rom[-2:] = (sum(rom[:-2]) & 65535).to_bytes(2, "little")
    (out / "improvements.json").write_text(json.dumps(report, indent=2) + "\n")
    return bytes(rom)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("base", "track", "out"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--lcd-probe", type=Path)
    args = parser.parse_args()
    result = rebuild(args.base.read_bytes(), args.track, args.out)
    if args.lcd_probe:
        from stage_lcd import compare_boot, verify

        probe = args.lcd_probe.resolve()
        control = args.base.read_bytes()
        verify(probe, args.out, result, control, pair_name="T87-T88")
        compare_boot(probe, control, result, args.out)
    (args.out / "T88.ws").write_bytes(result)
    print(hashlib.sha256(result).hexdigest())
