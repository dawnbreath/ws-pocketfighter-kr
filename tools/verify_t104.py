"""Exercise every T104 table record through the assembled 16-bit copier."""

import argparse
from pathlib import Path
from check_t101 import catalogue
from colour_layout import CLASS_SHARD_BANK_BASE, CONTEXT_MAP_BASE
from class_table import hash16


def verify(rom: bytes) -> None:
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_16, UC_HOOK_INSN
    from unicorn.x86_const import UC_X86_INS_OUT, UC_X86_REG_CS, UC_X86_REG_SP

    records = catalogue(rom, compact=True)
    cases = [
        (raw, 0 if ctx == 255 else ctx, out) for (raw, ctx), out in records.items()
    ]
    # Interleave banks. Include missing tiles to exercise the uncoloured path.
    cases.sort(key=lambda r: (hash16(r[0]) & 4095, r[1], r[0]))
    for n in range(128):
        raw = bytes([n, 255 - n]) * 8
        if (raw, 255) not in records:
            cases.append((raw, 0, (raw[:2] + bytes(2)) * 8))
    u = Uc(UC_ARCH_X86, UC_MODE_16)
    u.mem_map(0, 0x100000)
    u.mem_write(0x20000, rom[0xD0000:0xE0000])
    u.mem_write(0x61000, bytes.fromhex("9a00050020f4"))
    u.mem_write(0xFD6A, b"\x5a\xa5")
    u.mem_write(0x8204, b"\x01")
    u.reg_write(UC_X86_REG_CS, 0x6000)
    u.reg_write(UC_X86_REG_SP, 0xF000)
    ports = []

    def output(cpu, port, size, value, user):
        k = value - CLASS_SHARD_BANK_BASE
        if (port, size) != (0xC2, 1) or not 0 <= k < 16:
            raise ValueError("unexpected port write")
        start = (16 + k) << 16
        cpu.mem_write(0x20000, rom[start : start + 65536])
        ports.append(k)

    u.hook_add(UC_HOOK_INSN, output, None, 1, 0, UC_X86_INS_OUT)
    for n in range(0, len(cases), 128):
        block = cases[n : n + 128]
        block += cases[: 128 - len(block)]
        u.mem_write(0x500, b"".join(r[0] for r in block))
        u.mem_write(CONTEXT_MAP_BASE, bytes(128 | r[1] for r in block))
        u.mem_write(0x7000, bytes(4096))
        u.emu_start(0x61000, 0xFFFFF, count=300000)
        if u.reg_read(UC_X86_REG_SP) != 0xF000 or len(ports) != n + 128:
            raise ValueError("copier did not finish")
        if u.mem_read(0x7000, 4096) != b"".join(r[2] for r in block):
            raise ValueError(f"copier mismatch in block {n}")
    print(
        len(records),
        "records",
        len(cases) - len(records),
        "misses",
        len(set(ports)),
        "banks",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("rom", type=Path)
    verify(p.parse_args().rom.read_bytes())
