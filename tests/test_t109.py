"""Synthetic tests for the short colour table rows of T109; no game data."""

import json
from pathlib import Path
import unittest

import numpy as np

from class_table import hash16
from pose_colours import specs
from rebuild_t104 import PREFIX, TABLE
from rebuild_t107 import MORE
from rebuild_t109 import (
    FIRST_ROOM,
    PATCHES,
    key,
    place,
    shown,
    write_first,
    write_second,
)

EDITS = Path(__file__).parents[1] / "data/palettes/t109.json"


def rows(seed: int, count: int, context: int) -> dict:
    data = np.random.default_rng(seed).integers(0, 256, (count, 48), "u1")
    return {(r[:16].tobytes(), context): r[16:].tobytes() for r in data}


class Tables(unittest.TestCase):
    def build(self, first: dict, second: dict) -> bytes:
        rom = bytearray(b"\xff" * 0x200000)
        write_second(rom, second)
        for shard in range(16):
            bank = bytearray(65536)
            write_first(bank, first, shard)
            self.assertEqual(len(bank), 65536)
            rom[(16 + shard) << 16 : (17 + shard) << 16] = bank
        return bytes(rom)

    def test_every_row_is_found(self):
        old = rows(1, 600, 255), rows(2, 300, 7)
        new = {k: (out, 1) for k, out in rows(3, 900, 5).items()}
        first, second, left = place(*old, new)
        self.assertEqual(left, 0)
        self.assertEqual(len(first) + len(second), 1800)
        rom = self.build(first, second)
        for table in (*old, {k: v[0] for k, v in new.items()}):
            for (raw, context), out in table.items():
                self.assertEqual(shown(rom, raw, context), out)
                if context != 255:
                    self.assertIsNone(shown(rom, raw, 9))
        self.assertIsNone(shown(rom, bytes(range(16)), 5))

    def test_contexts_of_one_tile_share_a_table(self):
        old = rows(4, 50, 7)
        extra = {(raw, 5): (b"n" * 32, 1) for raw, _ in old}
        first, second, _ = place({}, old, extra)
        self.assertEqual((len(first), len(second)), (0, 100))
        rom = self.build(first, second)
        for (raw, _), out in old.items():
            self.assertEqual(shown(rom, raw, 7), out)
            self.assertEqual(shown(rom, raw, 5), b"n" * 32)

    def test_tiles_that_look_the_same_stay_plain(self):
        a = bytes.fromhex("00000000000000000000ffffffff0000")
        b = bytes.fromhex("80807f7f0000fefe0101000000000000")
        self.assertEqual(key(a), key(b))
        first, second, _ = place({(a, 255): b"a" * 32, (b, 255): b"b" * 32}, {}, {})
        self.assertEqual((first, second), ({}, {}))

    def test_frequent_tiles_go_first(self):
        same = [k for k in rows(5, 60000, 5) if hash16(k[0]) >> 12 == 3]
        old = {(raw, 255): b"o" * 32 for raw, _ in same[:FIRST_ROOM]}
        first, second, _ = place(old, {}, {same[-1]: (b"n" * 32, 9)})
        self.assertEqual(len(first), len(old))
        self.assertIn(same[-1], second)


class Code(unittest.TestCase):
    def test_patches_keep_their_length(self):
        for before, after in PATCHES.values():
            self.assertEqual(len(before), len(after))
        self.assertLess(PREFIX, TABLE)
        self.assertEqual(MORE, 5)

    def test_edits(self):
        for actor, poses in json.loads(EDITS.read_text()).items():
            for edit in (e for edits in poses.values() for e in edits):
                self.assertRegex(edit, r"^\S( \d+,\d+){2,}( [123]+)?$")
                self.assertIn(edit[0], specs()[actor]["materials"])


if __name__ == "__main__":
    unittest.main()
