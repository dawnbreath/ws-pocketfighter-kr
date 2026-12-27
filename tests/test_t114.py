"""Synthetic tests for the code and tables that T114 adds."""

import unittest

import numpy as np

from asm import assemble
from ending_colours import load
from rebuild_t114 import KEEP, MOVE, PICTURE_SPEC
from select_colours import COUNT, FIRST, LOW_FIRST, PLACES, ROWS, SPEC, border, pack


class Select(unittest.TestCase):
    def test_specs(self):
        self.assertEqual(set(load(SPEC)), {*PLACES, "GOUKI", "DAN"})
        self.assertEqual(set(load(PICTURE_SPEC)), {"C_5", "C_12", "C_13"})

    def test_palettes_leave_the_entries_of_the_hook(self):
        self.assertEqual((FIRST, FIRST + COUNT), (5, 16))
        self.assertFalse({4, 5, 6, 10, 12, 13, 15} & set(ROWS))

    def test_pack_keeps_colours_when_they_fit(self):
        rng = np.random.default_rng(1)
        cells = [rng.integers(k * 256, k * 256 + 9, (8, 8)) for k in (1, 5, 9)]
        lists, coded, wrong = pack(cells, 3)
        self.assertEqual(wrong, 0)
        for cell, (row, dots) in zip(cells, coded):
            shown = np.array([0] * FIRST + lists[row])[dots]
            self.assertTrue((shown == cell).all())

    def test_border(self):
        self.assertEqual(int(border()[2:29, 1:23].sum()), 0)

    def test_code_fits(self):
        code = assemble("select_keep", {"AT": KEEP[0] & 65535, "LOW_FIRST": LOW_FIRST})[0]
        self.assertLessEqual(len(code), KEEP[1] - KEEP[0])

    def test_move_code_fits(self):
        names = ("BASE", "NEXT", "SHOWN", "HASH", "COLOUR", "DONE", "SHADES", "PUT11")
        code, labels = assemble("select_move", {"AT": MOVE[0] & 65535, **dict.fromkeys(names, 299)})[:2]
        self.assertLessEqual(len(code), MOVE[1] - MOVE[0])
        self.assertLessEqual({"hold", "settle", "seen", "pick", "quota"}, set(labels))


if __name__ == "__main__":
    unittest.main()
