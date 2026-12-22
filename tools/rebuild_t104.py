"""Move T103 palette and table regions together, then recover deferred records."""

import argparse
from hashlib import sha256
from pathlib import Path
import struct
from asm import assemble
from check_t101 import catalogue, changed
from class_table import HEADER, CONTEXT_RECORD, hash16, validate_table
from colour_layout import CLASS_TABLE_BASE, CLASS_PREFIX_BASE, T104_SHIFT
from fighter_palettes import BASE, ROW_BASE, ROW_SIZE, POINTER_OFFSET
from rebuild_t103 import observations, select
from sharded_colour_table import context_prefix_index

T103 = "49e4a5addeeaa7cf0a58a0f1d8d6d7cd6806146741c0fbaefe8497208fcf6634"
TABLE = CLASS_TABLE_BASE - T104_SHIFT
PREFIX = CLASS_PREFIX_BASE - T104_SHIFT
PALETTE = BASE - T104_SHIFT
FLAGS = dict.fromkeys(
    "STAGE_BG PREFIX_INDEX CONTEXT SHARDED FULLTILE BPP4 HYBRID CTAB FPAL CARD_RAMPS CARD_DETAIL".split(),
    "1",
)


def relocate(bank: bytes, old: bytes, new: bytes, group: dict) -> bytes:
    if (
        len(bank) != 65536
        or not bank.startswith(old)
        or len(old) != len(new)
        or len(new) >= 0x800
    ):
        raise ValueError("unexpected VBlank code")
    if bank[PALETTE:BASE] != b"\xff" * T104_SHIFT:
        raise ValueError("occupied scene space")
    out = bytearray(bank)
    out[: len(new)] = new
    for i in range(12):
        offset = ROW_BASE + ROW_SIZE * i + POINTER_OFFSET
        ptr = struct.unpack_from("<H", bank, offset)[0]
        if ptr != BASE + 32 * (i + 1):
            raise ValueError("unexpected palette pointer")
        struct.pack_into("<H", out, offset, ptr - T104_SHIFT)
    start = CLASS_TABLE_BASE
    count = HEADER.unpack_from(bank, start)[1]
    end = start + 70 + count * CONTEXT_RECORD.size
    old_table = bank[start:end]
    validate_table(old_table)
    if bank[end:] != b"\xff" * (65536 - end):
        raise ValueError("occupied bank tail")
    rows = list(CONTEXT_RECORD.iter_unpack(old_table[6:-64]))
    for raw, options in group.items():
        (tile,) = options
        rows.append((hash16(raw), raw, 255, 0, tile))
    table = (
        HEADER.pack(b"CTB4", len(rows))
        + b"".join(CONTEXT_RECORD.pack(*r) for r in sorted(rows))
        + old_table[-64:]
    )
    validate_table(table, compact=True)
    index = context_prefix_index(table)
    out[PALETTE:PREFIX] = bank[BASE:CLASS_PREFIX_BASE]
    out[PREFIX:TABLE] = index.ljust(TABLE - PREFIX, b"\xff")
    out[TABLE:] = table.ljust(65536 - TABLE, b"\xff")
    return bytes(out)


def build(rom: bytes, dense: Path, contact: Path) -> bytes:
    if sha256(rom).hexdigest() != T103:
        raise ValueError("expected T103")
    before = catalogue(rom)
    proposals, priority, _ = observations(dense, contact)
    groups = select(rom, proposals, priority, target_base=TABLE)
    if [len(g) for g in groups] != [0] * 4 + [26] + [0] * 11:
        raise ValueError("unexpected deferred set")
    old, _ = assemble("col", FLAGS)
    new, _ = assemble("col", dict(FLAGS, T104_COMPACT="1"))
    result = bytearray(rom)
    for k in (13, *range(16, 32)):
        a = k << 16
        result[a : a + 65536] = relocate(
            rom[a : a + 65536], old, new, groups[0 if k == 13 else k - 16]
        )
    if result[0xD0000:0xE0000] != result[0x100000:0x110000]:
        raise ValueError("mirror mismatch")
    struct.pack_into("<H", result, len(result) - 2, sum(result[:-2]) & 65535)
    data = bytes(result)
    additions = changed(before, catalogue(data, compact=True))
    if additions != {raw: next(iter(v)) for raw, v in groups[4].items()}:
        raise ValueError("record mismatch")
    if (
        sha256(data).hexdigest()
        != "318de451496db39b69815da0f21c7903dacec6373c445b7c397da7293377ea81"
    ):
        raise ValueError("T104 output mismatch")
    print(len(before), len(additions), sha256(data).hexdigest())
    return data


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("t103", "dense", "contact", "output"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    a.output.write_bytes(build(a.t103.read_bytes(), a.dense, a.contact))
