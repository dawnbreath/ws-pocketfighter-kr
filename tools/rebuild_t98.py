"""Refine shared stage tiles and restore missing parts of Tabasa's captions."""

import argparse
import hashlib
from pathlib import Path
import struct

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import pieces
from paths import ROOT

from rebuild_t87 import decode_map
from rebuild_t92 import rebuild
from rebuild_t93 import fit as shared, joint
from rebuild_t94 import fit as ramps
from rebuild_t95 import BANK, T95, encode


def search(delta: np.ndarray, rows: np.ndarray, budget: int = 2000) -> tuple:
    """Choose palettes together, pruning with optimistic per-pixel minima."""
    best, result = joint(delta, rows)
    if len(rows) <= 3:
        return best, result
    possible = (delta.min(-1) <= 0).all(-1)
    order = np.argsort(possible.sum(-1), kind="stable")
    # Each unassigned cell can optimistically use a different row per pixel.
    bounds = np.where(possible[:, :, None, None], delta, 10**9).min(1)
    start = bounds.sum(0)
    choice = rows.copy()

    def visit(index: int, score: np.ndarray) -> None:
        nonlocal best, result, budget
        if budget <= 0 or score.min(-1).sum() >= best:
            return
        budget -= 1
        if index == len(order):
            best = score.min(-1).sum()
            result = choice.copy(), score.argmin(-1)
            return
        i = order[index]
        next_scores = score - bounds[i] + delta[i]
        costs = next_scores.min(-1).sum(-1)
        for j in np.argsort(costs, kind="stable"):
            if costs[j] >= best or not budget:
                break
            if possible[i, j]:
                choice[i] = j
                visit(index + 1, next_scores[j])

    visit(0, start)
    return best, result


def fit(
    rom: bytearray,
    n: int,
    address: int,
    offset: int,
    before: np.ndarray,
    target: np.ndarray,
    active: np.ndarray,
) -> None:
    shared(
        rom,
        n,
        address,
        offset,
        before,
        target,
        active,
        solver=search,
        include_single=True,
    )
    current = decode_map(rom, address, offset)
    ramps(rom, n, address, offset, current, target, active)


T98 = "25b1e94441458bd2915ab5370d24a59f207afdc0a4709a96328bb77a9db76d21"
CAPTIONS = {
    208: (0x4542, "레버리 소드"),
    209: (0x454B, "드래곤즈 로어"),
    211: (0x455D, "언터처블 포스"),
    212: (0x4566, "드래곤 아포칼립스"),
}


def missing_tile(parts: list, ink: np.ndarray) -> tuple[int, int]:
    """Find the only missing cell and a transparent donor in the bottom row."""
    h, w = ink.shape
    if h != 16 or w % 8:
        raise ValueError("unexpected caption dimensions")
    grid = {(y, x) for y in (0, 8) for x in range(0, w, 8)}
    occupied = {(y + 16, x + w // 2) for _, y, x in parts}
    holes = grid - occupied
    if len(holes) != 1 or len(parts) != len(grid) - 1:
        raise ValueError("expected one empty tile")
    y, x = holes.pop()
    if y != 8 or not ink[8:, x : x + 8].any():
        raise ValueError("no lower stroke to restore")
    for index, (_, dy, dx) in enumerate(parts):
        if (dy, dx) == (-8, -w // 2) and not ink[8:, :8].any():
            return index, x
    raise ValueError("no clear margin tile")


def restore_captions(rom: bytearray, font_path: Path) -> None:
    font = ImageFont.truetype(str(font_path), 14)
    for label, (command, text) in CAPTIONS.items():
        ptr = struct.unpack_from("<H", rom, BANK + command + 7)[0]
        parts = pieces.parse(rom[0x200000:], 0xF1, ptr)
        width = (len(parts) + 1) * 4
        image = Image.new("1", (width, 16))
        draw = ImageDraw.Draw(image)
        draw.fontmode = "1"
        draw.text(
            ((width - int(font.getlength(text))) // 2, 1), text, font=font, fill=1
        )
        ink = np.asarray(image, dtype=np.uint8) * 3
        donor, x = missing_tile(parts, ink)
        # Match the existing alignment and keep the list terminator intact.
        entry = BANK + ptr + donor * 4
        dest = 0xFCFB + (label - 208) * 16
        if (
            parts[donor][0] != 0x13E2
            or rom[BANK + dest : BANK + dest + 16] != b"\xff" * 16
        ):
            raise ValueError("unexpected donor or occupied caption slot")
        rom[BANK + dest : BANK + dest + 16] = encode(ink[8:, x : x + 8])
        struct.pack_into(
            "<Hbb", rom, entry, ((dest - 11) // 16) << 1, -8, x - width // 2
        )
        updated = pieces.parse(rom[0x200000:], 0xF1, ptr)
        rendered = pieces.render(rom[0x200000:], 0xF1, 11, updated)
        if not np.array_equal(np.asarray(rendered) == 255, ink == 3):
            raise ValueError(f"incomplete glyphs in {label}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("base", "track", "out"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--font", type=Path, default=Path(ROOT) / "fonts/Galmuri14.ttf")
    parser.add_argument("--lcd-probe", type=Path)
    args = parser.parse_args()
    base = args.base.read_bytes()
    pair = "T95-T98"
    result = bytearray(
        rebuild(base, args.track, args.out, fitter=fit, expected=T95, pair=pair)
    )
    restore_captions(result, args.font)
    result[-2:] = (sum(result[:-2]) & 65535).to_bytes(2, "little")
    if hashlib.sha256(result).hexdigest() != T98:
        raise ValueError("unexpected T98 output")
    if args.lcd_probe:
        from stage_lcd import compare_boot, verify

        probe = args.lcd_probe.resolve()
        verify(probe, args.out, bytes(result), base, pair_name=pair)
        compare_boot(probe, base, bytes(result), args.out)
    (args.out / "T98.ws").write_bytes(result)
    print(T98)


if __name__ == "__main__":
    main()
