"""Shared row search and fragmented text without ROM data."""

import unittest
from itertools import product

import numpy as np

from check_tabasa import route
from rebuild_t98 import missing_tile, search


class StageSearch(unittest.TestCase):
    def test_joint_change_with_four_users(self):
        delta = np.full((4, 8, 64, 16), 10**9, dtype=np.int64)
        delta[:, 0, :, 1] = 0
        delta[:, 2, :, 3] = -2
        rows = np.zeros(4, int)
        self.assertEqual(search(delta, rows, budget=0)[0], 0)
        score, (chosen, pattern) = search(delta, rows)
        self.assertEqual(score, -512)
        np.testing.assert_array_equal(chosen, [2] * 4)
        np.testing.assert_array_equal(pattern, np.full(64, 3))
        delta[1, 2, 0, 3] = 10**9
        self.assertEqual(search(delta, rows)[0], 0)

    def test_compare_exhaustive(self):
        rng = np.random.default_rng(98)
        for _ in range(4):
            delta = rng.integers(-12, 4, (4, 8, 5, 6), dtype=np.int64)
            delta[delta > 0] = 10**9
            delta[:, 0, :, 0] = 0
            choices = np.array(list(product(range(8), repeat=4)))
            scores = delta[np.arange(4), choices].sum(1).min(-1).sum(-1)
            score, (chosen, pattern) = search(delta, np.zeros(4, int), budget=5000)
            self.assertEqual(score, scores.min())
            self.assertEqual(
                score, delta[np.arange(4), chosen].sum(0)[np.arange(5), pattern].sum()
            )


class Tabasa(unittest.TestCase):
    def test_missing_lower_tile(self):
        parts = [(0, -16, -8), (0, -16, 0), (1, -8, -8)]
        ink = np.zeros((16, 16), np.uint8)
        ink[10, 11] = 3
        self.assertEqual(missing_tile(parts, ink), (2, 8))
        ink[9, 1] = 3
        with self.assertRaisesRegex(ValueError, "margin"):
            missing_tile(parts, ink)
        with self.assertRaisesRegex(ValueError, "empty tile"):
            missing_tile(parts[:-1], ink)

    def test_selector_order(self):
        steps = route()
        self.assertEqual(
            [int(k[1]) for k in steps if k[0] == "shot"], [207, 208, 209, 210, 212, 211]
        )
        self.assertEqual(len(steps), 62)
