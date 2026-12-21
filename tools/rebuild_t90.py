"""Repair T89 margin regressions with the upper eleven slots of rows 4..7."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

from asm import assemble
from rebuild_t87 import T86, TRACK, decode_map
from rebuild_t88 import cells, margins
from rebuild_t89 import LOADER
from saturn_stages import reference_image, stage_files
from stage_backgrounds import (
    BLOCK,
    DESCRIPTORS,
    EXTRA_BANK,
    EXTRA_TAG,
    EXTRA_TILES,
    FIRST_TILE,
    MARGIN_BANK,
    MARGIN_SIZE,
    MARGIN_STRIDE,
    MARGIN_TAG,
    PALETTE_BYTES,
    STAGE_BANK,
    TILE_DATA,
    encode_tile,
    word,
)

T89 = "81a911ba352745f415b3dcecbe5bf1eeed1f48ac5ee18011d838ef763f2c205f"


def install(rom: bytearray) -> None:
    tag = MARGIN_BANK + 8 * MARGIN_STRIDE
    if (
        rom[tag : tag + 8] != MARGIN_TAG
        or rom[EXTRA_BANK : EXTRA_BANK + 32768] != b"\xff" * 32768
    ):
        raise ValueError("unexpected stage layout")
    rom[tag : tag + 8] = EXTRA_TAG
    for name, address in (("stage_load", LOADER), ("stage_light", 0x37FF63)):
        old = assemble(name, {"MARGIN_TILES": 1})[0]
        new = assemble(name, {"MARGIN_TILES": 1, "EXTRA_COLOURS": 1})[0]
        if rom[address : address + len(new)] != old.ljust(len(new), b"\xff"):
            raise ValueError(f"unexpected {name} hook or occupied extension")
        rom[address : address + len(new)] = new


def partition(colours: dict) -> list:
    """Backtrack over whole cells. A map entry can address just one row."""

    def search(todo, groups):
        if not todo:
            return groups
        i = todo[0]
        for j in range(min(4, len(groups) + 1)):
            group = groups[j] if j < len(groups) else []
            if len(colours[i].union(*(colours[x] for x in group))) > 11:
                continue
            result = search(todo[1:], groups[:j] + [group + [i]] + groups[j + 1 :])
            if result is not None:
                return result
        return None

    result = search(sorted(colours, key=lambda i: -len(colours[i])), [])
    if result is None:
        raise ValueError("cannot fit colours into four rows")
    return result


def colour_table(base: bytes, address: int, rows: np.ndarray) -> bytes:
    """Use the original brightness ramp for every copied RGB444 colour."""
    table = np.frombuffer(base, "<u2", 16 * 64, address).reshape(16, 64)
    normal = word(base, address + PALETTE_BYTES + 2) // 128
    data = np.zeros((16, 128), dtype="<u2")
    data[:, :64] = table
    for i, value in enumerate(rows.ravel()):
        if value >= 0:
            source = np.flatnonzero(table[normal] == value)
            if not len(source):
                raise ValueError("unknown colour in stage ramp")
            data[:, 64 + i] = table[:, source[0]]
    return data.tobytes()


def repair(
    rom: bytearray,
    n: int,
    offset: int,
    before: np.ndarray,
    prior: np.ndarray,
    target: np.ndarray,
    active: np.ndarray,
) -> np.ndarray:
    address = (STAGE_BANK << 16) + n * BLOCK
    mapped = np.ndarray((26, 36), "<u2", rom, offset, strides=(128, 2))
    slots = mapped & 511
    start = MARGIN_BANK + n * MARGIN_STRIDE
    first = FIRST_TILE - MARGIN_SIZE // 32 - EXTRA_TILES
    shift = EXTRA_TILES * 32
    # Tile indices 32..63 stay in place in VRAM. The DMA now starts at 29.
    rom[start + shift : start + shift + MARGIN_SIZE] = rom[start : start + MARGIN_SIZE]
    rom[start : start + shift] = bytes(shift)
    old_error = np.abs(prior - target).sum(axis=-1)
    current = np.abs(before - target).sum(axis=-1)
    worse = active & (current > old_error)
    desired = np.where(worse[..., None], prior, before)
    words = cells((desired.astype(int) // 17) @ np.array([256, 16, 1]))
    needed = {
        tuple(cell): set(words[tuple(cell)].ravel())
        for cell in np.argwhere(cells(worse).any(axis=(2, 3)))
    }
    rows = np.full((4, 11), -1, dtype=int)
    private = iter(range(first, first + EXTRA_TILES))
    for j, group in enumerate(partition(needed)):
        colours = sorted(set.union(*(needed[cell] for cell in group)))
        rows[j, : len(colours)] = colours
        for cell in group:
            slot = int(slots[cell])
            if np.count_nonzero(slots == slot) > 1:
                slot = next(private, None)
                if slot is None:
                    raise ValueError("no private tile left")
            pattern = encode_tile(np.searchsorted(colours, words[cell]) + 5)
            pos = (
                start + 32 * (slot - first)
                if slot < FIRST_TILE
                else address + TILE_DATA + 32 * (slot - FIRST_TILE)
            )
            rom[pos : pos + 32] = pattern
            mapped[cell] = 0x2000 | ((4 + j) << 9) | slot
    end = start + shift + MARGIN_SIZE
    tile = address + TILE_DATA
    rom[end : end + 20] = rom[tile : tile + 20]
    return rows


def rebuild(control: bytes, base: bytes, track: Path, out: Path) -> bytes:
    if (
        hashlib.sha256(control).hexdigest() != T86
        or hashlib.sha256(base).hexdigest() != T89
    ):
        raise ValueError("expected T86 and T89 in order")
    with track.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != TRACK:
            raise ValueError("incorrect Saturn data track")
    sources = stage_files(track)
    rom = bytearray(base)
    install(rom)
    out.mkdir()
    report = {}
    for n in range(8):
        address = (STAGE_BANK << 16) + n * BLOCK
        desc = 0x340000 + word(base, 0x200000 + DESCRIPTORS + 2 * n)
        offset = 0x3D0000 + word(base, desc + 3)
        prior = decode_map(control, address, offset)
        before = decode_map(base, address, offset)
        target, active = margins(n, reference_image(sources[n], n))
        rows = repair(rom, n, offset, before, prior, target, active)
        p = EXTRA_BANK + n * 4096
        rom[p : p + 4096] = colour_table(base, address, rows)
        after = decode_map(rom, address, offset)
        e, f, g = [np.abs(im - target).sum(axis=-1) for im in (prior, before, after)]
        changed = (before != after).any(axis=-1)
        if not np.array_equal(changed, active & (f > e)) or not np.array_equal(
            after[changed], prior[changed]
        ):
            raise ValueError(f"unexpected ST{n:02} changes")
        name = f"ST{n:02}"
        report[name] = dict(
            improved=int(changed.sum()),
            gain=int((f - g).sum()),
            worse_after=int(((g > e) & active).sum()),
        )
        print(name, report[name], flush=True)
        Image.fromarray(np.hstack((before, after))).save(out / f"{name}-T89-T90.png")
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
        verify(probe, args.out, result, base, pair_name="T89-T90")
        compare_boot(probe, base, result, args.out)
    (args.out / "T90.ws").write_bytes(result)
    print(hashlib.sha256(result).hexdigest())
