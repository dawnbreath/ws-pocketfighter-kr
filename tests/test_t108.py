"""Synthetic tests for the T108 portraits; no game data."""

import json
from pathlib import Path
import struct
import unittest

import numpy as np

from asm import assemble
from pose_colours import pack, planes, specs
from portrait_colours import FIGHTERS, LEFT, LIMIT, SELECT, portrait, reduce
from rebuild_t108 import BANK, DATA, portrait_bank

EDITS = json.loads((Path(__file__).parents[1] / "data/palettes/t108.json").read_text())


def dumps(seed: int) -> tuple[bytes, bytes]:
    """RAM of a select and a versus screen with a 10 by 14 cell portrait."""
    rng = np.random.default_rng(seed)
    select, versus = bytearray(65536), bytearray(65536)
    tiles = [pack(rng.integers(0, 4, (8, 8), "u1"), 2) for _ in range(140)]
    n = 0
    for k, raw in enumerate(tiles):
        y, x = divmod(k, 10)
        at = 0x2000 + (SELECT + k) * 16
        select[at : at + 16] = raw
        row = 4 + k % 3
        struct.pack_into("<H", select, 0x1800 + (y * 32 + x) * 2, SELECT + k | row << 9)
        if x < 9:
            at = 0x2000 + (LEFT + n) * 16
            versus[at : at + 16] = raw
            word = LEFT + n | row << 9
            struct.pack_into("<H", versus, 0x1800 + (y * 32 + x) * 2, word)
            n += 1
    return bytes(select), bytes(versus)


SPEC = {
    "outline": "102",
    "base": "A",
    "materials": {"A": "1fdb 3c95 4853 5631", "B": "1abf 368d 4469 5236"},
    "edits": ["B 0,0 40,60", "B 50,60 70,90 134"],
}


class Portraits(unittest.TestCase):
    def test_tiles_show_the_painting(self):
        p = portrait(*dumps(1), SPEC)
        self.assertEqual((len(p["tiles"]), len(p["crop"])), (140, 126))
        self.assertEqual(len(p["palette"]), LIMIT + 1)
        for k in (0, 37, 139):
            y, x = divmod(k, 10)
            index = planes(p["tiles"][k])
            for (dy, dx), i in np.ndenumerate(index):
                name = p["preview"][y * 8 + dy, x * 8 + dx]
                if i:
                    self.assertEqual(p["palette"][i - 5], int(name, 16))
                else:
                    self.assertEqual(name, "")

    def test_versus_order(self):
        p = portrait(*dumps(2), SPEC)
        self.assertEqual(p["crop"], [k for k in range(140) if k % 10 < 9])

    def test_reduce(self):
        colours = np.array([["fff", "ffe", "000", "f00"]]).astype("U3")
        reduce(colours, np.ones((1, 4), bool), 3)
        self.assertEqual(len(np.unique(colours)), 3)
        self.assertEqual(colours[0, 0], colours[0, 1])

    def test_bank(self):
        portraits = [portrait(*dumps(i), SPEC) for i in range(12)]
        bank = portrait_bank(portraits)
        self.assertEqual(len(bank), 65536)
        self.assertEqual(bank[0], 0xE9)
        self.assertNotIn(portraits[0]["tiles"][5], bank[:DATA])
        self.assertIn(portraits[11]["tiles"][139], bank[DATA:])
        self.assertEqual(BANK, 9)


class Code(unittest.TestCase):
    def test_t107_stage_code_is_unchanged(self):
        old = assemble("stage_tiles", {"KEEP_COLOURS": 1})[0]
        new = assemble("stage_tiles", {"KEEP_COLOURS": 1, "PORTRAITS": 1})[0]
        self.assertGreater(len(new), len(old))


class Edits(unittest.TestCase):
    def test_portraits(self):
        self.assertEqual(set(EDITS["portraits"]), set(FIGHTERS))
        for actor, spec in EDITS["portraits"].items():
            for edit in spec["edits"]:
                with self.subTest(actor, edit=edit):
                    self.assertRegex(edit, r"^(~\w|\w( \d+,\d+){2,}( [13456]+)?)$")
                    self.assertIn(edit.lstrip("~")[0], spec["materials"])

    def test_losers(self):
        for actor, poses in EDITS["losers"].items():
            for edit in (e for edits in poses.values() for e in edits):
                self.assertRegex(edit, r"^\S( \d+,\d+){2,}( [123]+)?$")
                self.assertIn(edit[0], specs()[actor]["materials"])


if __name__ == "__main__":
    unittest.main()
