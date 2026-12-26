"""Synthetic tests for the code that T111 adds."""

import struct
import unittest

from asm import assemble
from rebuild_t111 import BUILDER_CALLS, PARTS, PATCHES, near, patch


def bank() -> bytearray:
    b = bytearray(b"\xff" * 65536)
    for at, (old, _, _) in PATCHES.items():
        b[at : at + len(old) // 2] = bytes.fromhex(old)
    return b


class Code(unittest.TestCase):
    def test_near(self):
        self.assertEqual(near(0xE8, 0x100, 0x110, 5), b"\xe8\x0d\x00\x90\x90")
        self.assertEqual(near(0xBD, 0x100, 0xD200, 3), b"\xbd\x00\xd2")

    def test_copier_keeps_its_size(self):
        self.assertEqual(*(len(assemble(n)[0]) for n in ("copier", "copier_skip")))

    def test_parts_do_not_overlap(self):
        ends = sorted(PARTS.values())
        self.assertTrue(all(a[1] <= b[0] for a, b in zip(ends, ends[1:])))

    def test_patch_changes_only_its_places(self):
        old, new = bank(), bank()
        patch(new)
        room = [(a, a + len(p[0]) // 2) for a, p in PATCHES.items()] + list(PARTS.values())
        for i, (a, b) in enumerate(zip(old, new)):
            if a != b:
                self.assertTrue(any(s <= i < e for s, e in room), hex(i))

    def test_patch_refuses_other_code(self):
        for at in (0x240, 0xF20):
            b = bank()
            b[at] ^= 1
            with self.assertRaises(ValueError):
                patch(b)

    def test_builder_entries(self):
        code = assemble("ready_tiles", {"BUILDER": 1})[0]
        for at, (old, new) in BUILDER_CALLS.items():
            self.assertEqual(len(new), len(old) // 2)
            to = at + 3 + struct.unpack_from("<H", new, 1)[0] & 65535
            self.assertIn(code[to - 0xFD70], (0x26, 0x8B))


if __name__ == "__main__":
    unittest.main()
