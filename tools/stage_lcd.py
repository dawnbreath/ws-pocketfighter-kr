"""Run isolated map/palette data on a small WSC display program in Beetle."""
import json
from pathlib import Path
import struct
import subprocess
import sys

import numpy as np
from PIL import Image

from stage_backgrounds import BLOCK, DESCRIPTORS, FIRST_TILE, PALETTE_BYTES, STAGE_BANK, TILE_DATA, word, margin_tiles, extra_colours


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
    prefix = margin_tiles(rom, stage)
    if prefix:
        copy(0x6000, 0x8000 + 32 * FIRST_TILE - len(prefix), prefix)
    extra = extra_colours(rom, stage, lut // 128)
    if extra:
        for row in range(4):
            copy(0x6800 + row * 22, 0xFE8A + row * 32, extra[row * 22:(row + 1) * 22])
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
    """Compare cold boots and replay an in-memory control state on the candidate."""
    size = 180 * 144 * 224
    raw = subprocess.check_output([probe, "--checkpoint"], input=control, timeout=45)
    state = raw[2 * size:]
    if not state:
        raise ValueError("missing frame 120 core state")
    before = np.frombuffer(raw, "<u2", count=size).reshape(180, 144, 224)
    replay = subprocess.check_output([probe, "--resume"], input=candidate + state, timeout=45)
    frames = np.frombuffer(replay, "<u2").reshape(240, 144, 224)
    after = frames[:180]
    changed = np.flatnonzero((before != after).any(axis=(1, 2)))
    if changed.size:
        raise ValueError(f"cold boot differs at frame {changed[0] + 1}")
    if not np.any(before != before[:, :1, :1]):
        raise ValueError("no graphics during cold boot")
    diverged = np.flatnonzero((frames[180:] != before[120:]).any(axis=(1, 2)))
    if diverged.size:
        raise ValueError(f"transferred boot state differs at frame {121 + diverged[0]}")
    # Preserve native resolution of three checkpoints for visual review.
    to_rgb(np.hstack(after[[59, 119, 179]])).save(folder / "boot-60-120-180.png")
    report = dict(scope="Beetle cold boot only", cold_frames=180, saved_after=120,
                  replay_frames=60, existing_saves_tested=0)
    (folder / "boot-replay.json").write_text(json.dumps(report, indent=2) + "\n")
    print("Matched 180 cold boot frames and 60 transferred-state frames")


def to_rgb(frame):
    pixels = frame.astype(np.uint32)
    rgb = np.stack([(pixels >> 11) * 255 // 31, ((pixels >> 5) & 63) * 255 // 63,
                    (pixels & 31) * 255 // 31], axis=-1)
    return Image.fromarray(rgb.astype("u1"))


def render_map(probe, rom, stage, rgb):
    r, g, b = rgb.transpose(2, 0, 1)
    expected = ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)
    lcd = np.empty_like(expected)
    for left, top in CORNERS:
        payload = cartridge(rom, stage, left, top)
        raw = subprocess.check_output([probe], input=payload, timeout=15)
        frame = np.frombuffer(raw, "<u2").reshape(144, 224)
        view = np.s_[top:top + 144, left:left + 224]
        diff = frame != expected[view]
        if diff.any():
            y, x = np.argwhere(diff)[0]
            raise ValueError(f"ST{stage:02} ({left},{top}) {diff.sum()} mismatches, "
                             f"first at {x},{y}: {frame[y,x]:04x} vs {expected[top+y,left+x]:04x}")
        lcd[view] = frame
    return lcd


CORNERS = ((0, 0), (64, 0), (0, 64), (64, 64))


def verify(probe, folder, candidate, control=None, *, pair_name="T86-T87"):
    changed = {}
    for stage in range(8):
        name = f"ST{stage:02}"
        with Image.open(folder / f"{name}-{pair_name}.png") as pair:
            rgb = np.asarray(pair, dtype=np.uint16)
        after = render_map(probe, candidate, stage, rgb[:, 288:])
        if control is not None:
            before = render_map(probe, control, stage, rgb[:, :288])
            delta = before != after
            if not np.array_equal(delta, (rgb[:, :288] != rgb[:, 288:]).any(axis=2)):
                raise ValueError(f"{name} changed pixels differ between map and LCD")
            changed[name] = int(delta.sum())
            to_rgb(np.hstack((before, after))).save(folder / f"{name}-LCD.png")
            Image.fromarray(delta).save(folder / f"{name}-changes.png")
    count = len(CORNERS) * 8 * (2 if control is not None else 1)
    result = dict(scope="isolated BG only", stages=8, lcd_frames=count,
                  pixels=count * 224 * 144, restored=count, changed_by_stage=changed)
    (folder / "isolated-lcd.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result)


if __name__ == "__main__":
    folder = Path(sys.argv[2])
    verify(Path(sys.argv[1]).resolve(), folder, (folder / "T87.ws").read_bytes())
