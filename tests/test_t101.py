"""Synthetic CTB4, ownership, rendering and assembly checks."""

from collections import Counter
import unittest
from pathlib import Path
import tempfile
import numpy as np
from asm import assemble
from rebuild_t101 import TILE, materials, consensus, regions, proposals
from rebuild_t99 import encode
from check_t101 import changed, measure


class Roster(unittest.TestCase):
    def test_palette_voting(self):
        tiles = [encode(np.full((8, 8), v)) for v in (1, 5, 9)]
        self.assertEqual(consensus(Counter({tiles[1]: 1, tiles[0]: 1})), tiles[0])
        self.assertEqual(consensus(Counter({tiles[1]: 2, tiles[0]: 1})), tiles[1])
        mixed = np.full((8, 8), 5)
        votes = []
        for x in range(3):
            tile = mixed.copy()
            tile[:, x] = 1
            votes.append(encode(tile))
        self.assertEqual(consensus(Counter(votes)), encode(mixed))

    def test_material_masks(self):
        for n in (1, 2, 3):
            mask = materials("FELICIA", n, 32, 39)
            self.assertEqual(set(np.unique(mask)), {0, 1, 2})
            self.assertEqual(mask[14, 18], 0)
            self.assertEqual(mask[5, 17], 2)
            self.assertEqual(mask[35, 8], 1)
        self.assertFalse(materials("GOUKI", -5, 30, 47).any())

    def test_flips_and_transparency(self):
        raw = bytes([15, 51]) * 8
        for f in range(4):
            blob = TILE.pack(0, 0, f, raw, bytes(32))
            [(src, out)] = regions(blob, "FELICIA", 7)
            self.assertEqual(src, raw)
            self.assertEqual(b"".join(out[i : i + 2] for i in range(0, 32, 4)), raw)
            self.assertEqual(measure(blob, {raw: out}, np.arange(16)), (48, 48, 48))

    def test_preexisting_records(self):
        with self.assertRaises(ValueError):
            changed({("a", 255): 1}, {("a", 255): 2})
        with self.assertRaises(ValueError):
            changed({}, {("a", 1): 2})
        self.assertEqual(changed({}, {("a", 255): 2}), {"a": 2})

    def test_missing_capture_set(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                proposals(Path(d))

    def test_code_fits(self):
        flags = dict.fromkeys(
            "STAGE_BG PREFIX_INDEX CONTEXT SHARDED FULLTILE BPP4 HYBRID CTAB FPAL".split(),
            "1",
        )
        old, _ = assemble("col", flags)
        new, _ = assemble("col", dict(flags, CARD_RAMPS="1"))
        self.assertLess(len(old), len(new))
        self.assertLess(len(new), 0x800)


class OpponentTests(unittest.TestCase):
    def test_opponent_masks(self):
        from opponent_t101 import mask

        for name, count in [
            ("KEN", 32),
            ("IBUKI", 9),
            ("CHUN-LI", 9),
            ("MORRIGAN", 1),
            ("ZANGIEF", 6),
        ]:
            for i in range(1, count + 1):
                m = mask(name, i, 64, 80)
                self.assertTrue(0 < m.max() <= 3)

    def test_actor_guard(self):
        from opponent_t101 import finish

        with self.assertRaises(ValueError):
            finish(b"", Path("."), Path("."))
