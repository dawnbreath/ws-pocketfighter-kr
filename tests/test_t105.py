"""Synthetic tests for pose-labelled colours; no game data."""

import re
import unittest

import numpy as np

from capture_t101 import catalogue_palettes
from class_table import hash16
from fighter_contexts import ACTOR_CONTEXTS, T105_CONTEXTS
from pose_colours import (
    align,
    attacks,
    draw,
    outline,
    flip,
    keyed,
    pack,
    paint,
    planes,
    solve,
    specs,
    vote,
)
from rebuild_t105 import CAPACITY, ORDER, choose, plain, ramp_safe, recolour


def tile(seed: int) -> bytes:
    return np.random.default_rng(seed).integers(0, 256, 16, "u1").tobytes()


class Data(unittest.TestCase):
    def test_specs(self):
        self.assertEqual(set(specs()), set(ORDER))
        for actor, spec in specs().items():
            with self.subTest(actor):
                self.assertEqual(len(spec["palette"]), 16)
                self.assertEqual(len(spec["t104"]), 16)
                self.assertIn("S", spec["materials"])
                for shades in spec["materials"].values():
                    self.assertEqual(len(shades), 3)
                    self.assertTrue(all(0 < s < 16 for s in shades))
                for edits in [
                    *spec["poses"].values(),
                    *spec["corrections"].values(),
                    *spec["templates"].values(),
                    *spec.get("attacks", {}).values(),
                ]:
                    for edit in edits:
                        self.assertRegex(edit, r"^\S( -?\d+,-?\d+){2,}( [123]+)?$")
                        self.assertIn(edit[0], spec["materials"])

    def test_palettes(self):
        for actor, palette in catalogue_palettes("t105").items():
            self.assertTrue(all(re.fullmatch("[0-9a-f]{3}", c) for c in palette), actor)

    def test_contexts(self):
        self.assertEqual(sorted(T105_CONTEXTS.values()), list(range(1, 13)))
        self.assertEqual(set(T105_CONTEXTS), set(ORDER))
        self.assertLessEqual(ACTOR_CONTEXTS.items(), T105_CONTEXTS.items())


class Tiles(unittest.TestCase):
    def test_codec(self):
        raw = tile(1)
        self.assertEqual(pack(planes(raw), 2), raw)
        self.assertEqual(pack(planes(raw)), plain(raw))
        for f in range(4):
            t = planes(raw)
            np.testing.assert_array_equal(flip(flip(t, f), f), t)

    def test_ramp_safe(self):
        t = planes(tile(2))
        out = pack(np.where(t > 0, 13, 0).astype("u1"))
        safe = planes(ramp_safe(tile(2), out))
        self.assertTrue((safe % 4 == t).all())
        self.assertTrue((safe[t > 0] // 4 == 3).all())

    def test_front_sprite_wins(self):
        full = bytes([255]) * 16
        source, output = draw(
            [
                (0, 0, 0, full, pack(np.full((8, 8), 5))),
                (0, 0, 0, full, pack(np.full((8, 8), 9))),
            ]
        )
        self.assertTrue((source == 3).all() and (output == 5).all())

    def test_paint_respects_shades(self):
        source = np.array([[0, 1, 2, 3]], "u1")
        labels = np.where(source > 0, 0, -1)
        got = paint(labels, source, ["R 0,0 3,0 23"], "SR")
        self.assertEqual(got.tolist(), [[-1, 0, 1, 1]])

    def test_taught_colour_reaches_every_tile(self):
        full = bytes([255]) * 16
        source, output = draw([(0, 0, 0, full, plain(full))])
        rows = [[(0, 0, 0, full, plain(full))]]
        pose = dict(n=9, source=source, output=output, rows=[(rows[0], False)])
        spec = dict(
            materials={"S": [1, 2, 3], "R": [5, 6, 7]},
            t104="S" * 16,
            lower=[],
            doubt=[],
            trust=0.3,
            corrections={},
            poses={"0": ["R 0,0 7,7"]},
        )
        result = vote([pose], *solve([pose], spec), spec)
        self.assertTrue((planes(result[full][0]) == 7).all())
        self.assertEqual(result[full][1], 9)


class Steady(unittest.TestCase):
    def test_labels_follow_a_shifted_pose(self):
        rng = np.random.default_rng(7)
        shape = np.zeros((24, 20), "u1")
        shape[4:, 4:16] = rng.integers(1, 4, (20, 12))
        known = np.where(shape > 0, 0, -1)
        known[14:16, 4:16] = 1
        moved, expected = np.zeros_like(shape), np.full(shape.shape, -1)
        moved[5:, :] = shape[4:-1, :]
        expected[5:, :] = known[4:-1, :]
        got, _ = align(moved, [(shape, known)], 3)
        self.assertGreater((got == expected)[moved > 0].mean(), 0.98)

    def test_outline_marks_cloth_beside_skin(self):
        source = np.array([[1, 1, 1, 3, 1]], "u1")
        labels = np.array([[0, 1, 1, 1, 1]])
        got = outline(source, labels, "SG", "S")
        self.assertEqual(got.tolist(), [[False, True, False, False, False]])


class Attacks(unittest.TestCase):
    def test_hand_correction_replaces_spread_label(self):
        full = bytes([255]) * 16
        source, output = draw([(0, 0, 0, full, plain(full))])
        rows = [([(0, 0, 0, full, plain(full))], False)]
        pose = dict(n=9, source=source, output=output, rows=rows)
        spec = dict(materials={"S": [1, 2, 3], "R": [5, 6, 7]}, trust=0.3)
        base = [np.zeros((8, 8), int)]
        labels, _ = attacks([pose], {0: base[0]}, base, spec)
        self.assertFalse((labels[0] == 1).any())
        spec["attacks"] = {"0": ["R 0,0 7,7"]}
        self.assertEqual(keyed(spec), {0})
        labels, _ = attacks([pose], {0: base[0]}, base, spec)
        self.assertTrue((labels[0] == 1).all())


class Rows(unittest.TestCase):
    def test_shared_tiles_keep_fallback(self):
        a, b, c = tile(3), tile(4), tile(5)
        red = lambda raw: pack(np.where(planes(raw) > 0, 6, 0).astype("u1"))
        blue = lambda raw: pack(np.where(planes(raw) > 0, 9, 0).astype("u1"))
        old = {(a, 255): blue(a)}
        colours = {n: {} for n in ORDER}
        colours["RYU"] = {a: (red(a), 5), b: (red(b), 5)}
        colours["KEN"] = {b: (blue(b), 5)}
        rows = choose(old, colours, {}, {a}, set())
        self.assertEqual(rows[a, 255], blue(a))
        self.assertEqual(rows[a, T105_CONTEXTS["RYU"]], red(a))
        self.assertEqual(rows[b, 255], plain(b))
        self.assertEqual(rows[b, T105_CONTEXTS["RYU"]], red(b))
        self.assertEqual(rows[b, T105_CONTEXTS["KEN"]], blue(b))
        self.assertNotIn((c, 255), rows)

    def test_capacity_never_drops_shared_rows(self):
        raws, i = [], 0
        while len(raws) < CAPACITY + 3:
            raw = i.to_bytes(4, "little") * 4
            i += 1
            if any(raw) and hash16(raw) >> 12 == 0:
                raws.append(raw)
        red = lambda raw: pack(np.where(planes(raw) > 0, 6, 0).astype("u1"))
        colours = {n: {} for n in ORDER}
        colours["RYU"] = {raw: (red(raw), 1) for raw in raws[1:]}
        old = {(raws[0], 255): red(raws[0])}
        rows = choose(old, colours, {raws[0]: "RYU"}, {raws[0]}, set())
        self.assertEqual(len(rows), CAPACITY)
        self.assertEqual(rows[raws[0], 255], red(raws[0]))

    def test_unobserved_row_uses_new_slots(self):
        raw = tile(6)
        spec = dict(
            t104="SSSSRRRR" + "S" * 8, materials={"S": [1, 2, 3], "R": [8, 9, 10]}
        )
        t = planes(raw)
        out = recolour(raw, pack(np.where(t > 0, 4 + t, 0).astype("u1")), spec)
        self.assertTrue((planes(out)[t > 0] == t[t > 0] + 7).all())


if __name__ == "__main__":
    unittest.main()
