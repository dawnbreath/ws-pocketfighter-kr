"""Synthetic tests for the code and tables that T112 adds."""

import struct
import unittest

import numpy as np

from asm import assemble
from ending_colours import load
from rebuild_t112 import AT, FLAG, NEW_TEST, OLD_TEST, ROOM, SPEC, STUBS, mark, source_sum
from stage_encode import HOOK_BANKS


class Code(unittest.TestCase):
    def test_old_builds_do_not_change(self):
        self.assertEqual(len(assemble("ready_tiles")[0]) <= ROOM, True)
        self.assertNotIn(struct.pack("<H", 0xD086), assemble("menu_tiles")[0])

    def test_entries(self):
        code = assemble("ready_tiles", {"STEP": 0xD089})[0]
        self.assertLessEqual(len(code), ROOM)
        self.assertEqual(code[0xCC : 0xCC + 5], bytes.fromhex("803e89d003"))
        self.assertIn(b"\xe8", assemble("menu_tiles", {"MAP_FLAG": 1})[0])
        self.assertLessEqual(len(assemble("battle_map")[0]), 0x1A)

    def test_stubs_fit_before_the_header(self):
        code = assemble("talk_stubs", {"AT": STUBS & 65535, "TALK_CODE": AT})[0]
        self.assertLess(STUBS + len(code), 0x3FFFE0)
        self.assertEqual(code.count(bytes.fromhex("eae08e0040")), 1)

    def test_tests_have_one_size(self):
        self.assertEqual(len(OLD_TEST), len(NEW_TEST))
        self.assertEqual(len(HOOK_BANKS), 17)
        self.assertLess(FLAG, 0x500)


class Pictures(unittest.TestCase):
    def test_spec(self):
        spec = load(SPEC)
        self.assertEqual(len(spec), 26)
        self.assertEqual(sum(n.startswith("E_") for n in spec), 12)

    def test_sum_and_mark_see_a_changed_dot(self):
        words = np.arange(220, dtype="u2").reshape(10, 22)
        tiles = [bytes([i % 251] * 16) for i in range(220)]
        one = {"words": words, "tiles": tiles}
        other = {"words": words, "tiles": list(tiles)}
        other["tiles"][5 * 22 + 6] = bytes(15) + b"\1"
        self.assertNotEqual(source_sum(one), source_sum(other))
        self.assertNotEqual(mark(one), mark(other))


if __name__ == "__main__":
    unittest.main()
