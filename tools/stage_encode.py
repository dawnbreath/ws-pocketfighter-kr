"""Write complete 36 by 26 battle maps into the T90 stage layout.

A map is 936 cells, each choosing one of 673 to 737 shared tiles, a flip and
one of eight palettes. 482 tiles sit in tile bank 1, the rest in the low slots
of bank 0 (see src/stage_tiles.asm). Rows 0-3 hold fifteen colours and rows 4-7 hold eleven; their
first five entries stay with the HUD.
"""

import struct

import numpy as np

from asm import assemble
from stage_backgrounds import (
    BLOCK,
    DESCRIPTORS,
    EXTRA_BANK,
    EXTRA_TAG,
    EXTRA_TILES,
    FIRST_TILE,
    MARGIN_BANK,
    MARGIN_OVERLAP,
    MARGIN_SIZE,
    MARGIN_STRIDE,
    MAX_STAGE_TILES,
    PALETTE_BYTES,
    STAGE_BANK,
    TILE_DATA,
    encode_tile,
    extra_colours,
    margin_tiles,
    word,
)

COLUMNS, ROWS = 36, 26
PREFIX = MARGIN_SIZE // 32 + EXTRA_TILES
HIGH = PREFIX + MAX_STAGE_TILES
# Bank 0 slots from 1 up to these multiples of 32 hold only monochrome stage
# tiles. The game streams its own tiles from the next slots on.
LOW_LIMIT = (192, 224, 224, 224, 224, 224, 224, 256)
CAPACITY = tuple(HIGH + n - 1 for n in LOW_LIMIT)
LOW_DATA = 0x30000
# The colour hook has one copy per class table shard.
HOOK_BANKS = (0x0D, *range(0x10, 0x20))
FIRST_COLOUR = (1, 1, 1, 1, 5, 5, 5, 5)


def map_offset(rom: bytes, stage: int) -> int:
    descriptor = 0x340000 + word(rom, 0x200000 + DESCRIPTORS + 2 * stage)
    return 0x3D0000 + word(rom, descriptor + 3)


def install_low_tiles(rom: bytearray) -> None:
    """Detour the rolling tile conversion and claim banks 03 and 04."""
    if rom[LOW_DATA : LOW_DATA + 0x20000] != b"\xff" * 0x20000:
        raise ValueError("occupied low tile banks")
    code = assemble("stage_tiles")[0]
    entry, body = 0x341, 0x3F0
    jump = b"\xe9" + struct.pack("<h", body - entry - 3) + b"\x90" * 3
    for bank in HOOK_BANKS:
        at = bank << 16
        if (
            rom[at + entry : at + entry + 6] != bytes.fromhex("81fb80017207")
            or rom[at + body : at + body + len(code)] != b"\xff" * len(code)
            or body + len(code) > 0x500
        ):
            raise ValueError(f"unexpected colour hook in bank {bank:02X}")
        rom[at + entry : at + entry + 6] = jump
        rom[at + body : at + body + len(code)] = code


def low_tiles(rom: bytes, stage: int) -> bytes:
    """Tiles 1 and up of bank 0 during a battle."""
    at = LOW_DATA + stage * BLOCK
    return bytes(rom[at + 32 : at + 32 * word(rom, at)])


def lit(palettes: np.ndarray, level: int, normal: int) -> np.ndarray:
    """RGB444 rows at one of the game's sixteen brightness steps."""
    p = palettes.astype(float)
    if level <= normal:
        p = p * level / normal
    else:
        p = p + (15 - p) * (level - normal) / (15 - normal)
    return np.rint(p).astype(int) @ [256, 16, 1]


def write_stage(
    rom: bytearray,
    stage: int,
    patterns: np.ndarray,
    palettes: np.ndarray,
    tile: np.ndarray,
    flip: np.ndarray,
    row: np.ndarray,
) -> None:
    """patterns: n x 8 x 8 indices; palettes: 8 x 16 x 3; the rest: 26 x 36.

    flip is 0-3: bit 0 mirrors left-right, bit 1 mirrors top-bottom.
    """
    if len(patterns) > CAPACITY[stage] or tile.max() >= len(patterns) or row.max() > 7:
        raise ValueError("map does not fit the tile slots")
    # Hooks recognise a battle map by the bank bit of its top row.
    top = np.isin(np.arange(len(patterns)), tile[0])
    order = np.argsort(~top, kind="stable")
    patterns, tile = patterns[order], np.argsort(order)[tile]
    for r, first in enumerate(FIRST_COLOUR):
        used = patterns[np.unique(tile[row == r])]
        if used.size and used.min() < first:
            raise ValueError(f"palette row {r} uses a reserved colour")
    block = (STAGE_BANK << 16) + stage * BLOCK
    margin = MARGIN_BANK + stage * MARGIN_STRIDE
    normal = word(rom, block + PALETTE_BYTES + 2) // 128
    if not margin_tiles(rom, stage) or not extra_colours(rom, stage, normal):
        raise ValueError("expected the T90 stage layout")
    data = b"".join(encode_tile(p) for p in patterns).ljust(CAPACITY[stage] * 32, b"\0")
    prefix, tiles, low = (
        data[: PREFIX * 32],
        data[PREFIX * 32 : HIGH * 32],
        data[HIGH * 32 :],
    )
    at = LOW_DATA + stage * BLOCK
    head = struct.pack("<H", LOW_LIMIT[stage]).ljust(32, b"\0")
    rom[at : at + 32 + len(low)] = head + low
    rom[margin : margin + len(prefix) + MARGIN_OVERLAP] = (
        prefix + tiles[:MARGIN_OVERLAP]
    )
    struct.pack_into("<H", rom, block + PALETTE_BYTES, len(tiles) // 2)
    rom[block + TILE_DATA : block + TILE_DATA + len(tiles)] = tiles
    for level in range(16):
        words = lit(palettes, level, normal).astype("<u2")
        # Slot 0 is transparent; keep the cartridge's backdrop value.
        base = np.frombuffer(rom, "<u2", 64, block + level * 128).reshape(4, 16).copy()
        base[:, 1:] = words[:4, 1:]
        extra = EXTRA_BANK + stage * 4096 + level * 256
        rom[block + level * 128 : block + (level + 1) * 128] = base.tobytes()
        rom[extra : extra + 216] = base.tobytes() + words[4:, 5:].tobytes()
    tag = MARGIN_BANK + 8 * MARGIN_STRIDE
    if rom[tag : tag + len(EXTRA_TAG)] != EXTRA_TAG:
        raise ValueError("stage layout tag was overwritten")
    first = FIRST_TILE - PREFIX
    slot = np.where(tile < HIGH, 0x2000 | first + tile, tile - HIGH + 1)
    cells = slot | row << 9 | (flip & 1) << 14 | (flip >> 1) << 15
    offset = map_offset(rom, stage)
    for y in range(ROWS):
        rom[offset + 128 * y : offset + 128 * y + 2 * COLUMNS] = (
            cells[y].astype("<u2").tobytes()
        )
