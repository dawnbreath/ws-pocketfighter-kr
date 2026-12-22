"""Synthetic transparency and CTB4 preservation tests."""

import unittest
import numpy as np

from class_table import HEADER, CONTEXT_RECORD, hash16
from rebuild_t99 import build, decode, encode, extend, flip, materials, eligible


class FighterColours(unittest.TestCase):
    def setUp(self):
        self.tile = np.arange(64, dtype="u1").reshape(8, 8) % 4
        self.raw = encode(self.tile)
        self.src = b"".join(self.raw[i : i + 2] for i in range(0, 32, 4))
        self.tint = encode(np.where(self.tile, self.tile + 4, 0))
        self.empty = HEADER.pack(b"CTB4", 0) + bytes(64)

    def test_planes_and_flips(self):
        np.testing.assert_array_equal(decode(self.src), self.tile)
        for f in range(4):
            np.testing.assert_array_equal(flip(flip(self.tile, f), f), self.tile)

    def test_skip_shared_strokes(self):
        stripe = np.zeros((8, 8), dtype="u1")
        stripe[:, :2] = 3
        self.assertFalse(eligible(stripe))
        stripe[0, 0] = 2
        self.assertTrue(eligible(stripe))
        self.assertFalse(eligible(stripe[:3]))

    def test_append_once(self):
        data = extend(self.empty, {self.src: {self.tint}})
        self.assertEqual(
            CONTEXT_RECORD.unpack_from(data, 6),
            (hash16(self.src), self.src, 255, 0, self.tint),
        )
        self.assertEqual(extend(data, {self.src: {self.raw}}), data)
        self.assertEqual(data[-64:], self.empty[-64:])

    def test_conflict_and_transparency(self):
        self.assertEqual(
            extend(self.empty, {self.src: {self.raw, self.tint}}), self.empty
        )
        with self.assertRaises(ValueError):
            extend(self.empty, {self.src: {bytes([255]) * 32}})

    def test_reject_unknown_input(self):
        with self.assertRaises(ValueError):
            materials(999, (40, 32))
        with self.assertRaises(ValueError):
            build(b"", None)
