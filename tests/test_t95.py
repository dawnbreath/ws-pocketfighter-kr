"""Test the card caption tools without ROM or Galmuri files."""

from pathlib import Path
import unittest

import numpy as np
from PIL import ImageFont

from rebuild_t95 import caption, encode, rebuild
from wsgfx import tile2


class KoreanCaptions(unittest.TestCase):
    def test_tile_roundtrip(self):
        pixels = np.random.default_rng(95).integers(0, 4, (8, 8), dtype=np.int8)
        np.testing.assert_array_equal(tile2(encode(pixels), 0), pixels)

    def test_center_ink_preserves_border(self):
        frame = np.full((16, 48), 2, np.int8)
        caption(frame[1:-1, 1:-1], "ABC", ImageFont.load_default(), 3, 0)
        self.assertTrue((frame[[0, -1]] == 2).all())
        self.assertTrue((frame[:, [0, -1]] == 2).all())
        y, x = np.nonzero(frame == 3)
        self.assertLessEqual(abs(int(x.min() + x.max()) - 47), 1)
        self.assertLessEqual(abs(int(y.min() + y.max()) - 15), 1)

    def test_clip_or_hole_fails_before_writing(self):
        for frame in (np.zeros((2, 2)), np.full((16, 64), -1)):
            before = frame.copy()
            with self.assertRaises(ValueError):
                caption(frame, "ABC", ImageFont.load_default(), 3, 0)
            np.testing.assert_array_equal(frame, before)

    def test_wrong_rom(self):
        with self.assertRaisesRegex(ValueError, "expected T94"):
            rebuild(b"bad", Path("."))
