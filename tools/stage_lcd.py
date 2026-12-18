"""Run isolated map/palette data on a small WSC display program in Beetle."""
import json
from pathlib import Path
import struct
import subprocess
import sys

import numpy as np
from PIL import Image

from stage_backgrounds import BLOCK, DESCRIPTORS, FIRST_TILE, PALETTE_BYTES, STAGE_BANK, TILE_DATA, word


def cartridge(rom, stage, left, top):
    desc = 0x340000 + word(rom, 0x200000 + DESCRIPTORS + 2 * stage)
    offset = 0x3D0000 + word(rom, desc + 3)
    cells = np.ndarray((26, 36), "<u2", rom, offset, strides=(128, 2))
    start = (STAGE_BANK << 16) + stage * BLOCK
    words, lut = struct.unpack_from("<HH", rom, start + PALETTE_BYTES)
    # Reproduce the game's 32-column VRAM wrap at the left and right extremes.
    scroll = (left - 32) % 256
    tilemap = np.zeros((32, 32), dtype="<u2")
    for column in range(28):
        tilemap[:26, (scroll // 8 + column) % 32] = cells[:, left // 8 + column]
    image = bytearray(65536)
    code = bytearray.fromhex("fa fc 0e 1f 31 c0 8e c0")  # CLI, CLD, DS=CS, ES=0

    def port(number, value):
        code.extend((0xB0, value, 0xE6, number))

    def copy(source, destination, data):
        image[source:source + len(data)] = data
        # MOV SI,source / MOV DI,destination / MOV CX,words / REP MOVSW
        code.extend(struct.pack("<BHBHBH", 0xBE, source, 0xBF, destination, 0xB9, len(data) // 2))
        code.extend(bytes.fromhex("f3 a5"))

    port(0, 0)
    port(0x60, 0xC0)
    copy(0x1000, 0x1000, tilemap.tobytes())
    copy(0x1800, 0xFE00, rom[start + lut:start + lut + 128])
    copy(0x2000, 0x8000 + 32 * FIRST_TILE, rom[start + TILE_DATA:start + TILE_DATA + words * 2])
    port(7, 2)
    port(0x10, scroll)
    port(0x11, top)
    port(0x14, 1)
    port(0, 1)
    code.extend(bytes.fromhex("eb fe"))
    image[:len(code)] = code
    image[-16:-11] = bytes.fromhex("ea 00 00 00 f0")
    image[-9] = 1
    image[-2:] = (sum(image) & 65535).to_bytes(2, "little")
    return image


def compare_boot(probe, control, candidate, folder):
    """Cold boot each cartridge with identical empty inputs and no user save RAM."""
    def capture(data):
        raw = subprocess.check_output([probe, "--cold"], input=data, timeout=45)
        return np.frombuffer(raw, "<u2").reshape(180, 144, 224)

    before, after = capture(control), capture(candidate)
    changed = np.flatnonzero((before != after).any(axis=(1, 2)))
    if changed.size:
        raise ValueError(f"cold boot differs at frame {changed[0] + 1}")
    if not np.any(before != before[:, :1, :1]):
        raise ValueError("no graphics during cold boot")
    # Preserve native resolution of three checkpoints for visual review.
    pixels = np.hstack(after[[59, 119, 179]]).astype(np.uint32)
    rgb = np.stack([(pixels >> 11) * 255 // 31, ((pixels >> 5) & 63) * 255 // 63,
                    (pixels & 31) * 255 // 31], axis=-1)
    Image.fromarray(rgb.astype("u1")).save(folder / "boot-60-120-180.png")
    print("Matched 180 cold boot frames")


def verify(probe, folder):
    rom = (folder / "T87.ws").read_bytes()
    count = 0
    for stage in range(8):
        with Image.open(folder / f"ST{stage:02}-T86-T87.png") as pair:
            rgb = np.asarray(pair, dtype=np.uint16)[:, 288:]
        r, g, b = rgb.transpose(2, 0, 1)
        expected = ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)
        for left, top in [(0, 0), (64, 0), (0, 64), (64, 64)]:
            payload = cartridge(rom, stage, left, top)
            raw = subprocess.check_output([probe], input=payload, timeout=15)
            frame = np.frombuffer(raw, "<u2").reshape(144, 224)
            diff = frame != expected[top:top + 144, left:left + 224]
            if diff.any():
                y, x = np.argwhere(diff)[0]
                raise ValueError(f"ST{stage:02} ({left},{top}) {diff.sum()} mismatches, "
                                 f"first at {x},{y}: {frame[y,x]:04x} vs {expected[top+y,left+x]:04x}")
            count += 1
    result = dict(scope="isolated BG only", stages=8, lcd_frames=count,
                  pixels=count * 224 * 144, restored=count)
    (folder / "isolated-lcd.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result)


if __name__ == "__main__":
    verify(Path(sys.argv[1]).resolve(), Path(sys.argv[2]))
