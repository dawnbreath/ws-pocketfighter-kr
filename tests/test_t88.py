"""Synthetic T88 tests without any game inputs."""

import unittest

import numpy as np

from rebuild_t88 import refine, reuse_patterns
from stage_backgrounds import encode_tile


class MarginTests(unittest.TestCase):
    def setUp(self):
        self.palettes = np.zeros((4, 16, 3), dtype=np.int16)
        self.palettes[:, 2] = [0, 15, 0]
        self.palettes[:, 3] = [15, 0, 0]
        self.tile = np.ones((8, 8), dtype="u1")
        self.tile[2, 1] = 2
        self.active = np.zeros((1, 2, 8, 8), dtype=bool)
        self.goal = np.zeros((*self.active.shape, 3), dtype=np.int16)

    def test_flipped_duplicate_frees_space_without_changing_other_cell(self):
        mapped = np.array([[0x2040, 0x2041]], dtype="<u2")
        packed = bytearray(encode_tile(self.tile) + encode_tile(self.tile[::-1, ::-1]))
        self.active[0, 0, 2, 1] = True
        self.goal[0, 0, 2, 1] = [255, 0, 0]
        refine(mapped, packed, self.palettes, self.goal, self.active)
        self.assertEqual(mapped.tolist(), [[0x2041, 0xE040]])
        red = self.tile.copy()
        red[2, 1] = 3
        self.assertEqual(packed, encode_tile(self.tile) + encode_tile(red))

    def test_only_strict_gains_allow_reuse(self):
        red = self.tile.copy()
        red[2, 1] = 3
        patterns = np.stack((self.tile, red))
        for active, goal, expected in [
            (False, [255, 0, 0], 0x2040),
            (True, [100, 100, 0], 0x2040),
            (True, [255, 0, 0], 0x2041),
        ]:
            with self.subTest(active=active, goal=goal):
                mapped = np.array([[0x2040, 0x2041]], dtype="<u2")
                self.active[0, 0, 2, 1] = active
                self.goal[0, 0, 2, 1] = goal
                reuse_patterns(mapped, patterns, self.palettes, self.goal, self.active)
                self.assertEqual(mapped.tolist(), [[expected, 0x2041]])

    def test_cross_bank_reuse_preserves_flip_and_colour(self):
        self.palettes[3, 2] = [0, 0, 15]
        self.palettes[1, 4] = [0, 0, 15]
        other = self.tile[:, ::-1].copy()
        other[2, 6] = 4
        mapped = np.array([[0x2040, 0x2241]], dtype="<u2")
        shown = reuse_patterns(
            mapped, np.stack((self.tile, other)), self.palettes, self.goal, self.active
        )
        self.assertEqual(mapped.tolist(), [[0x2040, 0x6640]])
        np.testing.assert_array_equal(shown[0, 1], self.tile[:, ::-1])

    def test_transparent_slot_rejected(self):
        with self.assertRaisesRegex(ValueError, "opaque"):
            refine(
                np.array([[0x2040, 0x2040]], dtype="<u2"),
                bytearray(32),
                self.palettes,
                self.goal,
                self.active,
            )
