"""Synthetic margin allocation and loader boundary checks."""

import unittest
from unittest.mock import patch

import numpy as np

from rebuild_t89 import LOADER, allocate, install_loader
from stage_backgrounds import MARGIN_BANK, MARGIN_SIZE, MARGIN_STRIDE, margin_tiles


class ExtraTiles(unittest.TestCase):
    def setUp(self):
        self.palettes = np.zeros((4, 16, 3), dtype=np.int16)
        self.palettes[:, 2] = [255, 0, 0]
        self.mapped = np.array([[0x2040, 0x2040]], dtype="<u2")
        self.before = np.zeros((1, 2, 8, 8, 3), dtype=np.uint8)
        self.goal = self.before.astype(np.int16)
        self.active = np.zeros(self.goal.shape[:-1], dtype=bool)

    def test_priority_and_duplicate_flip(self):
        # One recovered pixel outranks a larger gain with no recovery.
        self.goal[0, 0, :2, :2] = [255, 0, 0]
        self.goal[0, 1, 6, 7] = [255, 0, 0]
        self.active[:] = True
        prior = self.before.copy()
        prior[0, 1, 6, 7] = [255, 0, 0]
        with patch("rebuild_t89.MARGIN_SIZE", 32):
            packed = allocate(
                self.mapped, self.palettes, prior, self.before, self.goal, self.active
            )
            self.assertEqual(len(packed), 32)
            self.assertEqual(self.mapped[0, 0], 0x2040)
            self.assertEqual(self.mapped[0, 1] & 511, 63)
            self.goal[0, 0] = self.goal[0, 1, ::-1, ::-1]
            allocate(
                self.mapped, self.palettes, prior, self.before, self.goal, self.active
            )
            self.assertEqual(self.mapped[0, 0] ^ self.mapped[0, 1], 0xC000)

    def test_locked_and_equal_error(self):
        self.goal[0, 0, 0, 0] = [255, 0, 0]
        self.palettes[:, 2] = [254, 0, 0]
        self.goal[0, 1, 0, 0] = [127, 0, 0]
        self.active[0, 1] = True
        original = self.mapped.copy()
        result = allocate(
            self.mapped, self.palettes, self.before, self.before, self.goal, self.active
        )
        self.assertEqual(result, bytes(MARGIN_SIZE))
        np.testing.assert_array_equal(self.mapped, original)

    def test_loader_preserves_surroundings_and_detects_collisions(self):
        rom = bytearray(b"\xff" * (LOADER + 160))
        rom[LOADER : LOADER + 3] = b"old"
        self.assertEqual(margin_tiles(rom, 0), b"")
        with patch(
            "rebuild_t89.assemble",
            side_effect=lambda *a: (b"old" if len(a) == 1 else b"replacement", {}),
        ):
            rom[MARGIN_BANK] = 0
            with self.assertRaisesRegex(ValueError, "occupied"):
                install_loader(rom)
            rom[MARGIN_BANK] = 255
            install_loader(rom)
            self.assertEqual(rom[LOADER - 1 : LOADER + 12], b"\xffreplacement\xff")
            rom[MARGIN_BANK + 7 * MARGIN_STRIDE] = 3
            self.assertEqual(margin_tiles(rom, 7)[0], 3)
            self.assertEqual(margin_tiles(rom, 6)[0], 255)
            rom[MARGIN_BANK + MARGIN_SIZE] = 0
            with self.assertRaisesRegex(ValueError, "overlap"):
                margin_tiles(rom, 0)
            with self.assertRaisesRegex(ValueError, "unexpected"):
                install_loader(rom)
