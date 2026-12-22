"""Action replay and colour boundaries with synthetic data."""

import unittest
import numpy as np
from asm import assemble
from actions_t102 import paths, run_inputs
from rebuild_t102 import mask, paint, TILE, HEADS, EXTRA


class BattleActions(unittest.TestCase):
    def test_replay(self):
        modes = dict(paths())
        self.assertEqual(len(modes), 18)
        events = []
        frame = []

        def load(data):
            self.assertEqual(data, b"start")
            frame.clear()

        def step(n, keys):
            self.assertEqual(n, 1)
            self.assertTrue(set(keys) <= set("udlrab"))
            frame.append(keys)

        def sample(mode, i):
            self.assertEqual(len(frame), i)
            events.append((mode, i))

        run_inputs(step, lambda: b"start", load, sample)
        self.assertEqual(events, [(m, i) for m in modes for i in range(3, 97, 3)])

    def test_all_regions(self):
        self.assertEqual(len(HEADS), 12)
        for group, sign in [(HEADS, 1), (EXTRA, -1)]:
            for name, anchors in group.items():
                for i in range(1, len(anchors) + 1):
                    a = mask(name, i * sign, 64, 56)
                    self.assertEqual(a.shape, (56, 64))
                    self.assertTrue(0 < a.max() <= 3)

    def test_opponent(self):
        raw = bytes([255, 60]) * 8
        data = TILE.pack(0, 0, 0, raw, bytes(32))

        def output(m):
            [(src, out)] = paint("RYU", 1, data, m)
            self.assertEqual(src, raw)
            self.assertEqual(b"".join(out[i : i + 2] for i in range(0, 32, 4)), raw)
            return np.unpackbits(np.frombuffer(out, "u1").reshape(32, 1), axis=1)

        np.testing.assert_array_equal(output(False), output(True)[:, ::-1])

    def test_card_guard(self):
        flags = dict.fromkeys(
            "STAGE_BG PREFIX_INDEX CONTEXT SHARDED FULLTILE BPP4 HYBRID CTAB FPAL CARD_RAMPS".split(),
            "1",
        )
        a, _ = assemble("col", flags)
        b, _ = assemble("col", dict(flags, CARD_DETAIL="1"))
        self.assertTrue(len(a) < len(b) < 0x800)
        self.assertIn(bytes.fromhex("813e06fd1032"), b)
