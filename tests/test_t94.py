"""Synthetic RGB444 ramps and protected palette assignments."""

import unittest

import numpy as np

from rebuild_t94 import packed, ramp, refine


class StageRamps(unittest.TestCase):
    def test_rgb444_rounding(self):
        rgb = np.array([[8, 9, 255], [255, 128, 0]], dtype="u1")
        np.testing.assert_array_equal(packed(rgb), [0x01F, 0xF80])

    def test_full_rgb444_range(self):
        colours = np.arange(4096)
        for normal in (1, 6, 11, 14):
            table = ramp(colours, normal)
            self.assertTrue((table[0] == 0).all())
            self.assertTrue((table[-1] == 0xFFF).all())
            np.testing.assert_array_equal(table[normal], colours)
            for shift in (8, 4, 0):
                channel = (table.astype(int) >> shift) & 15
                self.assertTrue((np.diff(channel, axis=0) >= 0).all())

    def test_invalid_normal(self):
        for level in (0, 15):
            with self.assertRaises(ValueError):
                ramp(np.array([0xABC]), level)

    def test_shared_entry_and_inactive_pixel_stay_fixed(self):
        row = np.array([0x100, 0x200, 0x300])
        old = np.array([[17, 0, 0], [34, 0, 0], [51, 0, 0]], dtype="u1")
        target = np.array([[17, 0, 0], [0, 0, 0], [85, 0, 0]], dtype=np.int16)
        colours, indices = refine(
            row,
            np.array([True, False, False]),
            old,
            target,
            np.array([True, False, True]),
        )
        np.testing.assert_array_equal(colours, [0x100, 0x200, 0x500])
        np.testing.assert_array_equal(indices, [5, 6, 7])

    def test_improvement_cannot_outweigh_one_protected_pixel(self):
        old = np.zeros((300, 3), dtype="u1")
        target = np.full((300, 3), 255, dtype=np.int16)
        active = np.arange(300) > 0
        colours, _ = refine(
            np.array([0, 1]), np.array([False, True]), old, target, active
        )
        np.testing.assert_array_equal(colours, [0, 1])
