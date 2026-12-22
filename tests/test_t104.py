"""Synthetic boundary tests for the compact T104 catalogue."""

import struct
import unittest
from class_table import CONTEXT_RECORD, HEADER, hash16, validate_table
from rebuild_t104 import (
    BASE,
    CLASS_TABLE_BASE,
    PALETTE,
    PREFIX,
    TABLE,
    ROW_BASE,
    ROW_SIZE,
    POINTER_OFFSET,
    relocate,
    FLAGS,
)
from asm import assemble


def table(size: int) -> bytes:
    rows = []
    for i in range(size):
        raw = i.to_bytes(16, "little")
        tile = b"".join(raw[j : j + 2] + bytes(2) for j in range(0, 16, 2))
        rows.append((hash16(raw), raw, 255, 0, tile))
    return (
        HEADER.pack(b"CTB4", size)
        + b"".join(CONTEXT_RECORD.pack(*r) for r in sorted(rows))
        + bytes(64)
    )


def synthetic() -> bytearray:
    bank = bytearray(b"\xff" * 65536)
    bank[:4] = b"test"
    bank[BASE : BASE + 416] = bytes(range(16)) * 26
    for i in range(12):
        struct.pack_into(
            "<H", bank, ROW_BASE + i * ROW_SIZE + POINTER_OFFSET, BASE + 32 * (i + 1)
        )
    bank[CLASS_TABLE_BASE : CLASS_TABLE_BASE + 70] = table(0)
    return bank


class Compact(unittest.TestCase):
    def test_capacity(self):
        validate_table(table(1091))
        with self.assertRaises(ValueError):
            validate_table(table(1092))
        validate_table(table(1140), compact=True)
        with self.assertRaises(ValueError):
            validate_table(table(1141), compact=True)

    def test_addresses(self):
        old, _ = assemble("col", FLAGS)
        new, _ = assemble("col", dict(FLAGS, T104_COMPACT="1"))
        self.assertEqual(len(old), len(new))
        self.assertNotEqual(old, new)
        self.assertIn(b"\xbe" + struct.pack("<H", PALETTE), new)
        self.assertIn(struct.pack("<H", PREFIX), new)
        self.assertIn(struct.pack("<H", TABLE + 6), new)

    def test_relocation(self):
        b = synthetic()
        raw = bytes([0xAA, 0x55]) * 8
        tile = bytes([0xAA, 0x55, 0xFF, 0]) * 8
        c = relocate(bytes(b), b"test", b"next", {raw: {tile}})
        self.assertEqual(len(c), 65536)
        self.assertEqual(c[PALETTE : PALETTE + 416], b[BASE : BASE + 416])
        for i in range(12):
            p = ROW_BASE + i * ROW_SIZE + POINTER_OFFSET
            self.assertEqual(struct.unpack_from("<H", c, p)[0], PALETTE + 32 * (i + 1))
        self.assertEqual(HEADER.unpack_from(c, TABLE), (b"CTB4", 1))
        self.assertEqual(struct.unpack_from("<17H", c, PREFIX)[-1], 1)
        self.assertEqual(CONTEXT_RECORD.unpack_from(c, TABLE + 6)[-1], tile)
        self.assertEqual(c[0x1000:PALETTE], b[0x1000:PALETTE])

    def test_refuse_overlap(self):
        for offset in [0, PALETTE, BASE - 1, ROW_BASE + POINTER_OFFSET, 65535]:
            b = synthetic()
            b[offset] ^= 1
            with self.assertRaises(ValueError):
                relocate(bytes(b), b"test", b"next", {})
