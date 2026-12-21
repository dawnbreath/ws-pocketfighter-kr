"""Synthetic card input and LCD checks without game data."""

import struct
import unittest

import numpy as np

from check_card_bonus import check_readings, move_labels, routes, verify


class CardBonus(unittest.TestCase):
    def test_actions(self):
        cases = routes()
        self.assertEqual(len(cases), 8)
        for name, keys in cases.items():
            mode, slots = name.split("-")
            self.assertEqual(keys.count("A"), len(slots))
            self.assertEqual(keys.endswith("S"), mode == "solo")
            if mode == "four":
                self.assertEqual(sorted(slots), list("1346"))
                self.assertTrue(keys.startswith(cases["solo-" + slots[0]][:-1]))

    def test_readings(self):
        frames = {}
        for name, pair in zip(
            routes(), [(4, 3), (6, 7), (1, 2), (3, 7), (3, 1), (5, 7), (1, 1), (3, 7)]
        ):
            frame = np.zeros((144, 224, 3), np.uint8)
            frame[40:54, 88:95] = pair[0]
            frame[64:78, 88:95] = pair[1]
            frames[name] = frame
        check_readings(frames)
        frames["four-1346"][64, 88] = 0
        with self.assertRaisesRegex(ValueError, "inconsistent digit"):
            check_readings(frames)
        for frame in frames.values():
            frame.fill(0)
        with self.assertRaisesRegex(ValueError, "identical digits"):
            check_readings(frames)

    def test_reject_wrong_screen(self):
        frame = np.zeros((144, 224, 3), np.uint8)
        with self.assertRaisesRegex(ValueError, "LCD size"):
            verify(frame, frame[1:], {})

    def test_selection_table(self):
        bank = bytearray(65536)
        starts = [0xC0F3 - 9 * i for i in range(12, 0, -1)]
        struct.pack_into("<12H", bank, 0xBE6F, *starts)
        for pos in starts:
            bank[pos + 1 : pos + 3] = bytes([6, 1])
            bank[pos + 8] = 255
        self.assertEqual(move_labels(bytes(0x340000) + bank), [[(129, 145)]] * 12)
        bank[starts[0]] = 255
        with self.assertRaisesRegex(ValueError, "early"):
            move_labels(bytes(0x340000) + bank)
        bank[starts[0] + 8] = 0
        with self.assertRaisesRegex(ValueError, "boundary"):
            move_labels(bytes(0x340000) + bank)
