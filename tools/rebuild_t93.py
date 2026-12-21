"""Refine repeated scenery patterns on T92 with the existing eight palettes."""

from itertools import product
import numpy as np

from rebuild_t88 import cells
from rebuild_t92 import costs, main
from stage_backgrounds import (
    FIRST_TILE,
    MARGIN_BANK,
    MARGIN_STRIDE,
    MARGIN_OVERLAP,
    PALETTE_BYTES,
    TILE_DATA,
    encode_tile,
    extra_colours,
    margin_tiles,
    word,
)

T92 = "22e188c540821caf6a5f9f92ce5790e832708bd6aad28fae9c256ff7245b3f70"


def orient(tile: np.ndarray, entry: int) -> np.ndarray:
    """Apply the involutive hardware flips to align users with the stored pattern."""
    if entry & 0x8000:
        tile = tile[::-1]
    if entry & 0x4000:
        tile = tile[:, ::-1]
    return tile


def joint(delta: np.ndarray, rows: np.ndarray) -> tuple:
    """Minimize summed error under the same 4-bit index for all users."""
    count = len(rows)
    total = delta[np.arange(count), rows].sum(0)
    best = total.min(-1).sum()
    result = (rows, total.argmin(-1))
    if count <= 3:
        for choice in product(range(8), repeat=count):
            score = delta[np.arange(count), choice].sum(0)
            loss = score.min(-1).sum()
            if loss < best:
                best, result = loss, (choice, score.argmin(-1))
    else:
        for i, row in enumerate(rows):
            scores = total - delta[i, row] + delta[i]
            losses = scores.min(-1).sum(-1)
            j = losses.argmin()
            if losses[j] < best:
                choice = rows.copy()
                choice[i] = j
                best, result = losses[j], (choice, scores[j].argmin(-1))
    return best, result


def fit(
    rom: bytearray,
    n: int,
    address: int,
    offset: int,
    before: np.ndarray,
    target: np.ndarray,
    active: np.ndarray,
    *,
    solver=joint,
    include_single: bool = False,
) -> None:
    mapped = np.ndarray((26, 36), "<u2", rom, offset, strides=(128, 2))
    ids = mapped & 511
    lut = word(rom, address + PALETTE_BYTES + 2)
    palette = np.zeros((8, 16), dtype="<u2")
    palette[:4] = np.frombuffer(rom, "<u2", 64, address + lut).reshape(4, 16)
    palette[4:, 5:] = np.frombuffer(extra_colours(rom, n, lut // 128), "<u2").reshape(
        4, 11
    )
    start = address + TILE_DATA
    prefix = margin_tiles(rom, n)
    end = MARGIN_BANK + n * MARGIN_STRIDE + len(prefix)
    free = sorted(
        set(
            range(
                FIRST_TILE - len(prefix) // 32,
                FIRST_TILE + word(rom, address + PALETTE_BYTES) // 16,
            )
        )
        - set(ids.ravel())
    )

    def write(slot, pattern):
        pos = (end if slot < FIRST_TILE else start) + 32 * (int(slot) - FIRST_TILE)
        rom[pos : pos + 32] = encode_tile(pattern.reshape(8, 8))

    splits = []
    for slot in np.unique(ids[cells(active).any((2, 3))]):
        users = list(zip(*np.nonzero(ids == slot)))
        if len(users) < 2 and not include_single:
            continue

        def aligned(image):
            tiles = cells(image)
            return np.stack([orient(tiles[u], mapped[u]) for u in users])

        old = aligned(before).reshape(-1, 64, 3)
        goal = aligned(target).reshape(-1, 64, 3)
        mask = aligned(active).reshape(-1, 64)
        error = costs(old, goal, mask, palette.ravel()).astype(np.int64)
        delta = (
            (error - np.abs(old - goal).sum(-1)[..., None])
            .reshape(-1, 64, 8, 16)
            .transpose(0, 2, 1, 3)
        )
        # Never trade a protected pixel for improvements elsewhere, even on a
        # pattern spanning the entire world. Keep HUD and transparent slots free.
        delta[delta > 0] = 10**9
        delta[:, 4:, :, :5] = 10**9
        delta[:, :4, :, 0] = 10**9
        rows = np.array([(mapped[u] >> 9) & 7 for u in users])
        loss, (chosen, pattern) = solver(delta, rows)
        current = np.zeros(len(users), dtype=int)
        if loss < 0:
            write(slot, pattern)
            for i, u in enumerate(users):
                mapped[u] = (int(mapped[u]) & 0xE1FF) | (int(chosen[i]) << 9)
                current[i] = delta[i, chosen[i], np.arange(64), pattern].sum()
        # Rank private copies by their additional gain over the joint fit.
        for i, u in enumerate(users):
            scores = delta[i].min(-1).sum(-1)
            row = int(scores.argmin())
            if scores[row] < current[i]:
                splits.append(
                    (int(scores[row] - current[i]), u, row, delta[i, row].argmin(-1))
                )
    for dest, (_, u, row, pattern) in zip(
        free, sorted(splits, key=lambda item: item[:2])
    ):
        write(dest, pattern)
        mapped[u] = (int(mapped[u]) & 0xC000) | 0x2000 | (row << 9) | dest
    rom[end : end + MARGIN_OVERLAP] = rom[start : start + MARGIN_OVERLAP]


if __name__ == "__main__":
    main(fit, T92, "T92-T93", __doc__)
