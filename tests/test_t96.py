"""Synthetic LCD checks for T96. No ROM or emulator needed."""

import unittest

import numpy as np

from check_card_battle import PALETTE, sequence, verify_frame


class CardBattle(unittest.TestCase):
    def setUp(self):
        self.before = np.zeros((144, 224, 3), np.uint8)
        self.after = self.before.copy()

    def test_routes(self):
        for fighter, n in (("ryu", 56), ("ibuki", 57)):
            actions = sequence(fighter)
            self.assertEqual(actions[1::2], [["shot", str(i)] for i in range(n)])
            self.assertEqual(actions[0], ["wait", 400])
        with self.assertRaises(ValueError):
            sequence("unknown")

    def test_unaffected_screen(self):
        self.assertEqual(verify_frame(self.before, self.after, {}, "ryu", 40), 0)
        self.after[0, 0] = 255
        with self.assertRaisesRegex(ValueError, "unexpected changed"):
            verify_frame(self.before, self.after, {}, "ryu", 40)

    def test_both_icons_must_match(self):
        old = np.zeros((16, 16), np.uint8)
        new = old.copy()
        new[5, 6] = 1
        labels = {15: (old, new), 17: (old, new)}
        for y in [40, 88]:
            self.before[y : y + 16, 104:120] = PALETTE[old]
            self.after[y : y + 16, 104:120] = PALETTE[new]
        self.assertEqual(verify_frame(self.before, self.after, labels, "ryu", 41), 2)
        self.after[93, 110] = PALETTE[0]
        with self.assertRaisesRegex(ValueError, "wrong icon 17"):
            verify_frame(self.before, self.after, labels, "ryu", 41)

    def test_move_transparent_area(self):
        old = np.zeros((16, 48), np.uint8)
        new = old.copy()
        new[2, 4] = 3
        labels = {170: (old, new)}
        self.after[18, 92] = (255, 255, 204)
        self.assertEqual(verify_frame(self.before, self.after, labels, "ibuki", 55), 1)
        self.after[18, 93] = 8
        with self.assertRaisesRegex(ValueError, "unexpected changed"):
            verify_frame(self.before, self.after, labels, "ibuki", 55)
