"""Shared-pattern fitting without cartridge or emulator dependencies."""

import unittest
import numpy as np
from rebuild_t93 import joint, orient


class SharedScenery(unittest.TestCase):
    def test_hardware_flips(self):
        tile = np.arange(64).reshape(8, 8)
        for flags, corner in [(0, 0), (0x4000, 7), (0x8000, 56), (0xC000, 63)]:
            view = orient(tile, flags | 0x2E41)
            self.assertEqual(view[0, 0], corner)
            np.testing.assert_array_equal(orient(view, flags), tile)

    def test_requires_joint_palette_change(self):
        delta = np.full((3, 8, 64, 16), 10**9, dtype=np.int64)
        delta[:, 0, :, 1] = 0
        for i in range(3):
            delta[i, i + 4, :, 6] = -i
        loss, (rows, indices) = joint(delta, np.zeros(3, dtype=int))
        self.assertEqual(loss, -192)
        self.assertEqual(tuple(rows), (4, 5, 6))
        self.assertTrue((indices == 6).all())

    def test_one_locked_occurrence_blocks_other_gains(self):
        delta = np.full((5, 8, 64, 16), 10**9, dtype=np.int64)
        delta[:, 0, :, 1] = 0
        delta[:4, :, :, 2] = -765
        loss, (rows, indices) = joint(delta, np.zeros(5, dtype=int))
        self.assertEqual(loss, 0)
        self.assertTrue((rows == 0).all())
        self.assertTrue((indices == 1).all())

    def test_many_users_allow_one_row_switch(self):
        delta = np.full((4, 8, 64, 16), 10**9, dtype=np.int64)
        delta[:, 1, :, 5] = 0
        delta[2, 7, :, 5] = -1
        loss, (rows, _) = joint(delta, np.ones(4, dtype=int))
        self.assertEqual(loss, -64)
        self.assertEqual(tuple(rows), (1, 1, 7, 1))
