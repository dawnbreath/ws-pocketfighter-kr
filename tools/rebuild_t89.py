"""Build T89 from the verified T86 and T88 images and Saturn data track."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

from asm import assemble
from rebuild_t87 import T86, TRACK, decode_map
from rebuild_t88 import cells, margins
from saturn_stages import reference_image, stage_files
from stage_backgrounds import (
    BLOCK,
    DESCRIPTORS,
    FIRST_TILE,
    MARGIN_BANK,
    MARGIN_SIZE,
    MARGIN_OVERLAP,
    MARGIN_TAG,
    MARGIN_STRIDE,
    TILE_DATA,
    PALETTE_BYTES,
    STAGE_BANK,
    encode_tile,
    word,
)

T88 = "9d2b6affa824c8c52d4e85c31e4509a401d346475eb9c77817b58604a9ead15a"
LOADER = 0x36FF51


def install_loader(rom: bytearray) -> None:
    old, _ = assemble("stage_load")
    new, _ = assemble("stage_load", {"MARGIN_TILES": 1})
    if rom[LOADER : LOADER + len(new)] != old.ljust(len(new), b"\xff"):
        raise ValueError("unexpected T88 loader or occupied extension")
    tag = MARGIN_BANK + MARGIN_STRIDE * 8
    if rom[MARGIN_BANK : tag + len(MARGIN_TAG)] != b"\xff" * (
        8 * MARGIN_STRIDE + len(MARGIN_TAG)
    ):
        raise ValueError("occupied margin bank")
    rom[LOADER : LOADER + len(new)] = new
    rom[tag : tag + len(MARGIN_TAG)] = MARGIN_TAG


def allocate(
    mapped: np.ndarray,
    palettes: np.ndarray,
    prior: np.ndarray,
    before: np.ndarray,
    target: np.ndarray,
    active: np.ndarray,
) -> bytes:
    """Rank independent cell replacements by T86 recoveries, then T88 gain."""
    choices = []
    for y, x in np.argwhere(active.any(axis=(2, 3))):
        goal = target[y, x]
        old = np.abs(prior[y, x] - goal).sum(axis=-1)
        current = np.abs(before[y, x] - goal).sum(axis=-1)
        lut = palettes[:, None, None, 1:, :]
        error = np.abs(lut - goal[:, :, None]).sum(axis=-1)
        differs = (lut != before[y, x, :, :, None]).any(axis=-1)
        invalid = differs & (~active[y, x, :, :, None] | (error >= current[..., None]))
        error[invalid] = 1 << 20
        minimum = error.min(axis=-1)
        recovered = ((minimum <= old) & (current > old)).sum(axis=(1, 2))
        gain = (current - minimum).sum(axis=(1, 2))
        valid = [b for b in range(4) if gain[b] > 0]
        if not valid:
            continue
        bank = max(valid, key=lambda b: (recovered[b], gain[b]))
        indices = error[bank].argmin(axis=-1) + 1
        choices.append((int(recovered[bank]), int(gain[bank]), y, x, bank, indices))
    choices.sort(key=lambda row: row[:2], reverse=True)
    packed = bytearray()
    slots = {}
    for _, _, y, x, bank, indices in choices:
        variants = [
            (encode_tile(indices[::dy, ::dx]), flip)
            for flip, (dy, dx) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1)))
        ]
        pattern, flip = min(variants)
        if pattern not in slots:
            if len(packed) == MARGIN_SIZE:
                continue
            slots[pattern] = FIRST_TILE - MARGIN_SIZE // 32 + len(packed) // 32
            packed.extend(pattern)
        mapped[y, x] = 0x2000 | (flip << 14) | (bank << 9) | slots[pattern]
    return bytes(packed).ljust(MARGIN_SIZE, b"\x00")


def rebuild(control: bytes, base: bytes, track: Path, out: Path) -> bytes:
    if (
        hashlib.sha256(control).hexdigest() != T86
        or hashlib.sha256(base).hexdigest() != T88
    ):
        raise ValueError("expected T86 and T88 cartridges, in order")
    with track.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != TRACK:
            raise ValueError("incorrect Saturn data track")
    sources = stage_files(track)
    rom = bytearray(base)
    install_loader(rom)
    out.mkdir()
    report = {}
    for n in range(8):
        address = (STAGE_BANK << 16) + n * BLOCK
        desc = 0x340000 + word(base, 0x200000 + DESCRIPTORS + 2 * n)
        offset = 0x3D0000 + word(base, desc + 3)
        prior = decode_map(control, address, offset)
        before = decode_map(base, address, offset)
        mapped = np.ndarray((26, 36), "<u2", rom, offset, strides=(128, 2))
        lut = word(base, address + PALETTE_BYTES + 2)
        palette = np.frombuffer(base, "<u2", 64, address + lut).reshape(4, 16)
        rgb = (
            np.stack([(palette >> i) & 15 for i in (8, 4, 0)], axis=-1).astype(np.int16)
            * 17
        )
        target, active = margins(n, reference_image(sources[n], n))
        start = MARGIN_BANK + n * MARGIN_STRIDE
        rom[start : start + MARGIN_SIZE] = allocate(
            mapped, rgb, cells(prior), cells(before), cells(target), cells(active)
        )
        # The DMA prefix also supplies the first 10 words of tile 64.
        end = start + MARGIN_SIZE
        first = address + TILE_DATA
        rom[end : end + MARGIN_OVERLAP] = base[first : first + MARGIN_OVERLAP]
        after = decode_map(rom, address, offset)
        e, f, g = [np.abs(im - target).sum(axis=-1) for im in (prior, before, after)]
        changed = (before != after).any(axis=-1)
        if (changed & (~active | (g >= f))).any():
            raise ValueError(f"ST{n:02} unexpected change")
        name = f"ST{n:02}"
        report[name] = dict(
            improved=int(changed.sum()),
            gain=int((f - g).sum()),
            worse_before=int(((f > e) & active).sum()),
            worse_after=int(((g > e) & active).sum()),
        )
        print(name, report[name], flush=True)
        Image.fromarray(np.hstack((before, after))).save(out / f"{name}-T88-T89.png")
    rom[-2:] = (sum(rom[:-2]) & 65535).to_bytes(2, "little")
    (out / "improvements.json").write_text(json.dumps(report, indent=2) + "\n")
    return bytes(rom)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("control", "base", "track", "out"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--lcd-probe", type=Path)
    args = parser.parse_args()
    base = args.base.read_bytes()
    result = rebuild(args.control.read_bytes(), base, args.track, args.out)
    if args.lcd_probe:
        from stage_lcd import compare_boot, verify

        probe = args.lcd_probe.resolve()
        verify(probe, args.out, result, base, pair_name="T88-T89")
        compare_boot(probe, base, result, args.out)
    (args.out / "T89.ws").write_bytes(result)
    print(hashlib.sha256(result).hexdigest())
