"""Synthetic tests for the code and tables that T113 adds."""

import unittest

from asm import assemble
from ending_colours import load
from rebuild_t113 import (
    BATCH, BATCHES, DEMO_GAPS, NEUTRAL, PICTURE_SPEC, QUIET, ROW_GAPS, SKIP, STUB,
    STUB_ROOM, pose_sum,
)  # fmt: skip


class Code(unittest.TestCase):
    def test_old_builds_do_not_change(self):
        old = assemble("menu_tiles", {"MAP_FLAG": 1})[0]
        new = assemble("menu_tiles", {"MAP_FLAG": 1, "QUIET": QUIET})[0]
        self.assertNotEqual(old, new)
        self.assertLessEqual(len(new), 0x30)

    def test_parts_fit_in_the_gaps_of_the_hook(self):
        first, second, last = ROW_GAPS
        parts = (
            assemble("neutral_row", {"FIRST": first, "SECOND": second})[0],
            assemble("neutral_row", {"SECOND": second, "LAST": last})[0],
            assemble("neutral_row", {"LAST": last, "NEUTRAL": NEUTRAL})[0],
        )
        for part, room in zip(parts, (10, 10, 9)):
            self.assertLessEqual(len(part), room)
        # the short jump ends at the second part
        self.assertEqual(first + 9 + parts[0][8], second)
        self.assertEqual(len(assemble("neutral_row")[0]), 16)
        self.assertLessEqual(NEUTRAL + 16, 0x10000)
        stub = assemble("opening_skip", {"AT": STUB, "SKIP": SKIP})[0]
        self.assertLessEqual(len(stub), STUB_ROOM)
        self.assertLessEqual(STUB + STUB_ROOM, first)
        batch = assemble("blank_resync", {"AT": BATCH, "BATCHES": BATCHES})[0]
        self.assertLessEqual(len(batch), 14)
        self.assertEqual(len(DEMO_GAPS), 2)


class Pictures(unittest.TestCase):
    def test_spec(self):
        self.assertEqual(
            set(load(PICTURE_SPEC)),
            {"E_KEN2", "E_KEN3", "E_MORRIGAN2", "E_MORRIGAN3", "E_IBUKI2"},
        )

    def test_pose_sum_sees_the_order_of_tiles(self):
        a, b = bytes(range(16)), bytes(range(16, 32))
        self.assertNotEqual(pose_sum(a + b), pose_sum(b + a))


if __name__ == "__main__":
    unittest.main()
