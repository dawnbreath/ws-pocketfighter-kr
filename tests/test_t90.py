"""Generated palette data and actual 16-bit lighting code."""

import shutil
import unittest
import numpy as np
from rebuild_t90 import partition, colour_table

try:
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_16, UC_HOOK_INSN
    from unicorn.x86_const import (
        UC_X86_INS_IN,
        UC_X86_INS_OUT,
        UC_X86_REG_CS,
        UC_X86_REG_DS,
        UC_X86_REG_SP,
    )
except ImportError:
    Uc = None


class ColourRows(unittest.TestCase):
    def test_backtracking(self):
        colours = {i: set(range(i * 10, i * 10 + 10)) for i in range(4)}
        colours[4] = {0, 10}
        groups = partition(colours)
        self.assertEqual(len(groups), 4)
        self.assertEqual(sorted(sum(groups, [])), list(range(5)))
        for group in groups:
            self.assertLessEqual(len(set.union(*(colours[x] for x in group))), 11)
        with self.assertRaises(ValueError):
            partition({0: set(range(12))})

    def test_original_ramp(self):
        table = np.arange(1024, dtype="<u2").reshape(16, 64)
        source = table.tobytes() + bytes(2) + (128 * 8).to_bytes(2, "little")
        rows = table[8, :44].reshape(4, 11)
        result = np.frombuffer(colour_table(source, 0, rows), "<u2").reshape(16, 128)
        np.testing.assert_array_equal(result[:, :64], table)
        np.testing.assert_array_equal(result[:, 64:108], table[:, :44])
        with self.assertRaises(ValueError):
            colour_table(source, 0, rows + 1000)

    @unittest.skipUnless(Uc and shutil.which("nasm"), "needs NASM and Unicorn")
    def test_vblank_preserves_hud_and_fighter_slots(self):
        from asm import assemble

        binary, _ = assemble("stage_light", {"EXTRA_COLOURS": 1})
        u = Uc(UC_ARCH_X86, UC_MODE_16)
        u.mem_map(0, 0x100000)
        u.mem_write(0x7FF63, binary)
        u.mem_write(0x61000, bytes.fromhex("9a63ff0070f4"))
        u.mem_write(0x8384, bytes.fromhex("77b60070"))
        # Column 0 is empty at the right end of a map; column 8 never is.
        u.mem_write(0x1011, b"\x20")
        ports = {7: 2, 0xC2: 0xD3}

        def output(cpu, port, size, value, data):
            ports[port] = value
            if port == 0x48:
                self.assertEqual((value, ports[0xC2]), (128, 0xCA))
                addr = (ports[0x42] << 16) | ports[0x40]
                cpu.mem_write(ports[0x44], bytes(cpu.mem_read(addr, ports[0x46])))

        u.hook_add(
            UC_HOOK_INSN, lambda cpu, p, s, d: ports[p], None, 1, 0, UC_X86_INS_IN
        )
        u.hook_add(UC_HOOK_INSN, output, None, 1, 0, UC_X86_INS_OUT)
        for light in range(16):
            u.reg_write(UC_X86_REG_CS, 0x6000)
            u.reg_write(UC_X86_REG_SP, 0xF000)
            u.mem_write(0xFD00, bytes([15 - light]))
            record = bytes((i + light) % 256 for i in range(216))
            u.mem_write(0x27000 + light * 256, record)
            u.mem_write(0xFE00, b"\xcc" * 512)
            u.emu_start(0x61000, 0x61005, count=1000)
            self.assertEqual(ports[0xC2], 0xD3)
            self.assertEqual(u.reg_read(UC_X86_REG_DS), 0)
            expected = (
                record[:128]
                + b"".join(
                    b"\xcc" * 10 + record[i : i + 22] for i in range(128, 216, 22)
                )
                + b"\xcc" * 256
            )
            self.assertEqual(u.mem_read(0xFE00, 512), expected)
