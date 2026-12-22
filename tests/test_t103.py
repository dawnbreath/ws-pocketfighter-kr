"""Private-data-free tests for T103 capture, filtering and bank limits."""

from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
import numpy as np
from actions_t102 import run_inputs
from audit_t103 import compare
from contact_t103 import run_contact
from gi_t103 import panels
from rebuild_t103 import HEADS, TILE, mask, ranked


class Frames(unittest.TestCase):
    def test_all_frames(self):
        events = []

        def step(n, b):
            self.assertTrue(set(b) <= set("abudlr"))

        for fn, count, length, options in [
            (run_inputs, 18, 96, {"dense": True}),
            (run_contact, 8, 100, {}),
        ]:
            events.clear()
            fn(
                step,
                lambda: None,
                lambda _: None,
                lambda m, i: events.append((m, i)),
                **options,
            )
            self.assertEqual(len(set(events)), count * length)
            self.assertEqual([i for m, i in events], list(range(1, length + 1)) * count)

    def test_budget(self):
        group = {b"x": (0, 64, b""), b"a": (1, 5, b""), b"y": (1, 5, b"")}
        self.assertEqual(ranked(group, 2), [b"y", b"a"])
        self.assertEqual(ranked(group, 0), [])
        with self.assertRaises(ValueError):
            ranked(group, -1)

    def test_gi_panel(self):
        raw = bytes([255, 60]) * 8
        for f in range(4):
            blob = TILE.pack(0, 0, f, raw, bytes(32))
            tile = panels(blob, (1, 4, 3))[raw]
            self.assertEqual(b"".join(tile[i : i + 2] for i in range(0, 32, 4)), raw)
            self.assertEqual(tile[3::4], bytes(8))
            high = bytes([0, 240, 240, 240, 240, 0, 0, 0])
            if f & 1:
                high = high.replace(b"\xf0", b"\x0f")
            self.assertEqual(tile[2::4], high[::-1] if f & 2 else high)

    def test_regions(self):
        for actor, anchors in HEADS.items():
            for i in range(1, len(anchors) + 1):
                if actor == "KEN" and i == 11:
                    continue
                m = mask(actor, i, 80, 64)
                self.assertEqual(m.dtype, np.uint8)
                self.assertTrue(0 < int(m.max()) <= 3)

    def test_source_comparison(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp, "a"), Path(tmp, "b")
            for root, k in [(a, 0), (b, 1)]:
                root.mkdir()
                lines = ["mode,frame,visible,extra,accent,colors,pose"]
                for i in range(3):
                    data = TILE.pack(
                        k if i == 1 else 0, 0, 0, bytes(16), bytes([k]) * 32
                    )
                    key = sha256(data).hexdigest()
                    (root / (key + ".bin")).write_bytes(data)
                    lines.append(f"ra,{i},350,{k},{k},4," + (key if i != 2 else ""))
                (root / "samples.csv").write_text("\n".join(lines))
            counts = compare(a, b)
            self.assertEqual(
                (
                    counts["attempts"],
                    counts["old_valid"],
                    counts["matched"],
                    counts["restored"],
                ),
                (3, 2, 1, 1),
            )
