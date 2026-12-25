"""Synthetic tests for the second colour table and the T107 edits; no game data."""

import json
from pathlib import Path
import struct
import unittest

import numpy as np

from class_table import hash16
from fighter_contexts import T105_CONTEXTS
from pose_colours import specs
from rebuild_t105 import plain
from rebuild_t107 import HASHES, MORE, ROWS, bitmap, fits, write_more

EDITS = Path(__file__).parents[1] / "data/palettes/t107.json"


def lookup(rom: bytes, raw: bytes, context: int):
    """The search of more_colours.asm."""
    h = hash16(raw)
    bank = rom[(MORE + (h >> 14)) << 16 :][:65536]
    start, end = struct.unpack_from("<2H", bank, (h >> 8 & 63) * 2)
    for at in range(start, end, 2):
        row = bank[ROWS + (at - HASHES) * 25 :][:50]
        if struct.unpack_from("<H", bank, at)[0] == h and row[:16] == raw:
            if row[16] in (255, context):
                return row[18:]
    return None


class SecondTable(unittest.TestCase):
    def setUp(self):
        data = np.random.default_rng(1).integers(0, 256, (900, 48), "u1")
        self.rows = {
            (r[:16].tobytes(), 255 if i % 3 else 7): r[16:].tobytes()
            for i, r in enumerate(data)
        }
        self.rom = bytearray(b"\xff" * 0x100000)
        write_more(self.rom, self.rows)

    def test_every_row_is_found(self):
        for (raw, context), out in self.rows.items():
            self.assertEqual(lookup(self.rom, raw, 7), out)
            self.assertEqual(lookup(self.rom, raw, 9), out if context == 255 else None)
        self.assertIsNone(lookup(self.rom, bytes(range(16)), 7))

    def test_bitmap_has_every_hash(self):
        maps = [bitmap(self.rows, s) for s in range(16)]
        for raw, _ in self.rows:
            h = hash16(raw)
            self.assertTrue(maps[h >> 12][(h & 0xFFF) >> 3] >> (h & 7) & 1)
        self.assertLessEqual(sum(int.from_bytes(m).bit_count() for m in maps), 900)

    def test_occupied_bank(self):
        with self.assertRaises(ValueError):
            write_more(self.rom, self.rows)

    def test_a_tile_is_in_one_table(self):
        a, b, c, gem = (bytes([i]) * 16 for i in range(1, 5))
        old = {(a, 255): b"o" * 32, (gem, 3): b"g" * 32}
        poses = {"KEN": {a: (b"x" * 32, 1), b: (b"y" * 32, 1), c: (plain(c), 1)}}
        kept, more = fits(old, {gem: b"n" * 32}, poses)
        self.assertEqual(kept, {(a, 255): b"o" * 32})
        self.assertEqual(
            more, {(gem, 255): b"n" * 32, (b, T105_CONTEXTS["KEN"]): b"y" * 32}
        )


class Edits(unittest.TestCase):
    def test_format(self):
        for actor, poses in json.loads(EDITS.read_text()).items():
            for edit in (e for edits in poses.values() for e in edits):
                with self.subTest(actor, edit=edit):
                    self.assertRegex(edit, r"^\S( \d+,\d+){2,}( [123]+)?$")
                    self.assertIn(edit[0], specs()[actor]["materials"])


if __name__ == "__main__":
    unittest.main()
