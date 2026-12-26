"""Synthetic tests for the repainted poses and the table room of T110."""

from collections import Counter
import json
import struct
import unittest

from fighter_contexts import T105_CONTEXTS
from pose_colours import specs
from portrait_colours import FIGHTERS
from rebuild_t105 import plain
from rebuild_t108 import BANK
from rebuild_t110 import KEEP, PALETTES, count, pixels, rank, recolour
from repaint_colours import EDITS, windows
from stage_encode import HOOK_BANKS

import numpy as np

RYU, KEN = T105_CONTEXTS["RYU"], T105_CONTEXTS["KEN"]
A, B, C = (bytes([n] * 16) for n in (1, 2, 3))
X, Y = b"x" * 32, b"y" * 32


class Rows(unittest.TestCase):
    def test_pixels(self):
        blank = bytes(32)
        self.assertEqual(pixels(blank, blank), 0)
        self.assertEqual(pixels(blank, b"\x81\x80" + bytes(30)), 2)
        self.assertEqual(pixels(blank, b"\xff" * 32), 64)

    def test_frames_are_counted_per_fighter(self):
        cells = (0, 0, 0, A), (8, 0, 1, A), (0, 8, 0, B)
        seen = count([{(FIGHTERS.index("KEN"), cells): (3, 0)}] * 2)
        self.assertEqual(seen, {(A, KEN): 12, (B, KEN): 6})

    def test_points(self):
        old = {(A, RYU): X, (B, 255): X}
        frames = Counter({(A, RYU): 2, (B, RYU): 1, (B, KEN): 4, (C, KEN): 5})
        rows = rank(
            old,
            {"RYU": {A: (Y, 9)}, "KEN": {C: (Y, 9)}},
            {"KEN": {B: (Y, 9)}},
            frames,
        )
        self.assertEqual(rows[A, RYU], (X, 2 * pixels(X, plain(A)) + KEEP))
        self.assertEqual(rows[B, 255], (X, 5 * pixels(X, plain(B)) + KEEP))
        self.assertEqual(rows[C, KEN], (Y, 5 * pixels(Y, plain(C))))
        self.assertEqual(rows[B, KEN], (Y, 4 * pixels(Y, plain(B)) + KEEP))

    def test_a_repaint_replaces_the_old_row(self):
        rows = rank({(A, KEN): X}, {}, {"KEN": {A: (Y, 1)}}, Counter())
        self.assertEqual(rows, {(A, KEN): (Y, KEEP)})

    def test_plain_rows_stay_only_over_a_shared_row(self):
        old = {(A, KEN): plain(A), (B, 255): X, (B, KEN): plain(B)}
        rows = rank(old, {}, {}, Counter())
        self.assertEqual(set(rows), {(B, 255), (B, KEN)})


class Colours(unittest.TestCase):
    def test_only_the_named_colours_change(self):
        rom, at = bytearray(0x200000), 0x1234
        want = {}
        for actor in PALETTES:
            colours = [int(c, 16) for c in specs()[actor]["palette"]]
            for k in (*HOOK_BANKS, BANK):
                struct.pack_into("<16H", rom, (k << 16) + at, *colours)
            for i, c in PALETTES[actor].items():
                colours[i] = int(c, 16)
            want[actor] = tuple(colours)
        recolour(rom)
        for k in (*HOOK_BANKS, BANK):
            found = struct.unpack_from("<16H", rom, (k << 16) + at)
            self.assertEqual(found, want["GOUKI"])
        with self.assertRaises(ValueError):
            recolour(rom)

    def test_windows(self):
        source = np.zeros((9, 9), "u1")
        source[4, 4] = 3
        found = windows(source, source > 0)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0], source.tobytes())

    def test_edits(self):
        edits = json.loads(EDITS.read_text())
        self.assertEqual(set(edits), set(FIGHTERS))
        for actor, poses in edits.items():
            for pose, shapes in poses.items():
                self.assertRegex(pose, r"^[0-9a-f]{10}$")
                for edit in shapes:
                    self.assertRegex(edit, r"^(\S>)?\S( \d+,\d+){2,}( [123]+)?$")
                    for m in edit.split()[0].split(">"):
                        self.assertIn(m, specs()[actor]["materials"])


if __name__ == "__main__":
    unittest.main()
