"""Synthetic tests for the large second colour table of T122; no game data."""

import json
import unittest
from pathlib import Path

import numpy as np
from pose_colours import specs
from rebuild_t104 import TABLE
from rebuild_t107 import BITS
from rebuild_t109 import key
from rebuild_t122 import GROUP, LOW, NEW, OLD, SIZE, shown, table

EDITS = Path(__file__).parents[1] / "data/palettes/t122.json"


def rom(rows: list[tuple]) -> bytes:
    """Empty first table, full filter, the given second table."""
    old = bytearray(b"\xff" * SIZE)
    for bank in range(16, 32):
        base = bank << 16
        old[base : base + TABLE + 6] = bytes(TABLE + 6)
        old[base + BITS : base + BITS + 512] = b"\xff" * 512
    return table(rows) + bytes(old)


class LargeTable(unittest.TestCase):
    def test_every_row_is_found(self):
        data = np.random.default_rng(1).integers(0, 256, (5000, 48), "u1")
        tiles = [(r[:16].tobytes(), r[16:].tobytes()) for r in data]
        data = rom([(*key(raw), 5, out) for raw, out in tiles])
        self.assertEqual(len(data), 2 * SIZE)
        for raw, out in tiles:
            self.assertEqual(shown(data, raw, 5), out)
            self.assertIsNone(shown(data, raw, 9))

    def test_own_row_before_the_row_for_all(self):
        raw = bytes(range(16))
        data = rom([(*key(raw), 255, b"a" * 32), (*key(raw), 5, b"b" * 32)])
        self.assertEqual(shown(data, raw, 5), b"b" * 32)
        self.assertEqual(shown(data, raw, 9), b"a" * 32)

    def test_full_bank_is_refused(self):
        with self.assertRaises(ValueError):
            table([(0, i, 5, bytes(32)) for i in range(3000)])

    def test_patches_keep_their_length(self):
        self.assertEqual((len(OLD), len(GROUP)), (len(NEW), len(LOW)))

    def test_edits(self):
        for actor, poses in json.loads(EDITS.read_text()).items():
            materials = specs()[actor]["materials"]
            for name, lines in poses.items():
                self.assertEqual(len(name), 10)
                for line in lines:
                    for m in line.split()[0].split(">"):
                        self.assertIn(m, materials, (actor, name, line))


if __name__ == "__main__":
    unittest.main()
