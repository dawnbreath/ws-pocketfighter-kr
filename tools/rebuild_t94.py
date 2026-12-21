"""Fit RGB444 colours in the four extended background rows of T93."""

import numpy as np

from rebuild_t87 import decode_map
from rebuild_t88 import cells
from rebuild_t92 import costs, main
from rebuild_t93 import orient
from stage_backgrounds import (
    EXTRA_BANK,
    FIRST_TILE,
    MARGIN_BANK,
    MARGIN_OVERLAP,
    MARGIN_STRIDE,
    PALETTE_BYTES,
    TILE_DATA,
    encode_tile,
    extra_colours,
    margin_tiles,
    word,
)

T93 = "9685cca33371976a1041273273fe11debc4165b86027b103af0b71438575e8d9"


def packed(rgb: np.ndarray) -> np.ndarray:
    return ((rgb.astype(int) + 8) // 17) @ np.array([256, 16, 1])


def refine(
    row: np.ndarray,
    locked: np.ndarray,
    old: np.ndarray,
    goal: np.ndarray,
    active: np.ndarray,
) -> tuple:
    """Try one colour substitution at a time, keeping every prior pixel feasible."""
    palette = row.astype(int)
    candidates = np.unique(np.concatenate([palette, packed(goal[active])]))
    error = costs(old, goal, active, candidates)
    # A forbidden pixel must outweigh the largest possible whole-row gain.
    error[error >= 100000] = 10**9
    slots = np.searchsorted(candidates, palette)
    best = error[:, slots].min(1).sum()
    while True:
        change = None
        for j in np.flatnonzero(~locked):
            others = error[:, np.delete(slots, j)].min(1)
            totals = np.minimum(others[:, None], error).sum(0)
            k = totals.argmin()
            if totals[k] < best:
                change = j, k
                best = totals[k]
        if change is None:
            break
        slots[change[0]] = change[1]
    final = error[:, slots]
    if (final.min(1) >= 100000).any():
        raise ValueError("no legal colour for a protected pixel")
    return candidates[slots], final.argmin(1) + 5


def ramp(colours: np.ndarray, normal: int) -> np.ndarray:
    """Use the stage loader's linear fade to black and flash to white."""
    if not 0 < normal < 15:
        raise ValueError("expected an intermediate light level")
    rgb = (colours.astype(int)[:, None] >> np.array([8, 4, 0])) & 15
    level = np.arange(16)[:, None, None]
    shades = np.where(
        level < normal,
        rgb * level / normal,
        rgb + (15 - rgb) * (level - normal) / (15 - normal),
    )
    return (np.rint(shades).astype(int) @ [256, 16, 1]).astype("<u2")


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
    ids = mapped & 511
    unique = np.bincount(ids.ravel())[ids] == 1
    banks = (mapped >> 9) & 15
    normal = word(rom, address + PALETTE_BYTES + 2) // 128
    rows = np.frombuffer(extra_colours(rom, n, normal), "<u2").reshape(4, 11)
    lut = np.ndarray(
        (16, 44), "<u2", rom, EXTRA_BANK + n * 4096 + 128, strides=(256, 2)
    )
    start = address + TILE_DATA
    end = MARGIN_BANK + n * MARGIN_STRIDE + len(margin_tiles(rom, n))
    for j, row in enumerate(rows):
        users = banks == 4 + j
        locked = np.isin(row, packed(cells(before)[users & ~unique]))
        selected = users & unique
        if not selected.any():
            continue
        old = cells(before)[selected].reshape(-1, 3)
        goal = cells(target)[selected].reshape(-1, 3)
        mask = cells(active)[selected].reshape(-1)
        colours, indices = refine(row, locked, old, goal, mask)
        changed = np.flatnonzero(colours != row)
        lut[:, 11 * j + changed] = ramp(colours[changed], normal)
        for cell, indices8 in zip(
            zip(*np.nonzero(selected)), indices.reshape(-1, 8, 8)
        ):
            slot = int(ids[cell])
            pos = (end if slot < FIRST_TILE else start) + 32 * (slot - FIRST_TILE)
            rom[pos : pos + 32] = encode_tile(orient(indices8, mapped[cell]))
    rom[end : end + MARGIN_OVERLAP] = rom[start : start + MARGIN_OVERLAP]

    # Allow any single-use tile to adopt one of the new rows. Use the
    # first pass as the baseline so we can never undo a gain.
    selected = unique & cells(active).any((2, 3))
    old = cells(decode_map(rom, address, offset))[selected].reshape(-1, 64, 3)
    goal = cells(target)[selected].reshape(-1, 64, 3)
    mask = cells(active)[selected].reshape(-1, 64)
    prior = np.abs(old - goal).sum((1, 2))
    for j, row in enumerate(lut[normal].reshape(4, 11)):
        error = costs(old, goal, mask, row)
        error[..., lut[15, 11 * j : 11 * j + 11] != 0xFFF] = 100000
        loss = error.min(-1).sum(-1)
        for i, cell in enumerate(zip(*np.nonzero(selected))):
            if loss[i] >= prior[i]:
                continue
            prior[i] = loss[i]
            slot = int(ids[cell])
            pos = (end if slot < FIRST_TILE else start) + 32 * (slot - FIRST_TILE)
            rom[pos : pos + 32] = encode_tile(error[i].argmin(-1).reshape(8, 8) + 5)
            mapped[cell] = 0x2000 | ((4 + j) << 9) | slot
    rom[end : end + MARGIN_OVERLAP] = rom[start : start + MARGIN_OVERLAP]


if __name__ == "__main__":
    main(fit, T93, "T93-T94", __doc__)
