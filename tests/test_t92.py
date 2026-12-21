"""Synthetic constraints for palette fitting."""

import unittest

import numpy as np

from rebuild_t92 import choose, costs


class PaletteFit(unittest.TestCase):
    def test_inactive_and_equal_error_changes_blocked(self):
        before = np.zeros((1, 3, 3), dtype="u1")
        goal = np.array([[[17, 0, 0], [34, 0, 0], [34, 0, 0]]], dtype=np.int16)
        active = np.array([[True, False, True]])
        error = costs(before, goal, active, np.array([0, 0x200]))
        self.assertEqual(error[0, :, 0].tolist(), [17, 34, 34])
        self.assertEqual(error[0, :, 1].tolist(), [100000, 100000, 0])

    def test_fills_around_pinned_colours(self):
        cost = np.array([[[12, 0, 30], [0, 8, 7]]])
        prior = np.array([12])
        self.assertEqual(choose(cost, prior, [0], limit=2), [0, 1])
        self.assertEqual(choose(cost, prior, [2, 0], limit=2), [2, 0])
        self.assertEqual(choose(cost, prior, [2], limit=2), [2])

    def test_no_improvement_preserves_row(self):
        self.assertEqual(choose(np.zeros((1, 64, 4)), np.zeros(1), [3]), [3])
