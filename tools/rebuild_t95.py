"""Localize card labels in T94 and repair three clipped captions."""

import argparse
from hashlib import sha256
from pathlib import Path
import struct

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from paths import ROOT
import pieces
import wsgfx

T94 = "61361f4a220204ada02c828806c61a4cf46a56ea1dbc13ce92103e5763790b82"
T95 = "418e968ed9035d2a2389dbcd86f5a81950babab84f90f2c5d40ed626fdbc2c50"
BANK = 0x310000
# Offsets within F1. No tile counts or screen positions change.
COMMANDS = {
    15: 0x37C8,
    17: 0x37DA,
    127: 0x41CF,
    131: 0x41F3,
    134: 0x420E,
    170: 0x43EC,
    172: 0x43FE,
}
COMPACT = "Galmuri11-Condensed.ttf"
REGULAR = "Galmuri11.ttf"


def layout(rom: bytes, label: int) -> list:
    base, bank, ptr = struct.unpack_from("<HBxxxH", rom, BANK + COMMANDS[label] + 1)
    if bank != 0xF1:
        raise ValueError("unexpected label bank")
    parts = pieces.parse(rom[0x200000:], bank, ptr)
    left = min(x for _, _, x in parts)
    top = min(y for _, y, _ in parts)
    result = []
    for i, (w, y, x) in enumerate(parts):
        if w & 0xC000:
            raise ValueError("unexpected tile flip")
        result.append(
            (
                BANK + ptr + 4 * i,
                BANK + base + 16 * ((w & 0x1FFE) >> 1),
                x - left,
                y - top,
            )
        )
    return result


def read_label(rom: bytes, label: int) -> np.ndarray:
    tiles = layout(rom, label)
    pixels = np.full(
        (max(t[3] for t in tiles) + 8, max(t[2] for t in tiles) + 8), -1, dtype=np.int8
    )
    for _, pos, x, y in tiles:
        pixels[y : y + 8, x : x + 8] = wsgfx.tile2(rom, pos)
    return pixels


def caption(
    box: np.ndarray, text: str, font: ImageFont.FreeTypeFont, ink: int, paper: int
) -> None:
    # Render on a padded surface to measure actual ink before centring.
    mask = Image.new("1", (int(font.getlength(text)) + 16, 32))
    draw = ImageDraw.Draw(mask)
    draw.fontmode = "1"
    draw.text((8, 6), text, font=font, fill=1)
    glyph = mask.crop(mask.getbbox())
    h, w = box.shape
    x, y = (w - glyph.width) // 2, (h - glyph.height) // 2
    if min(x, y) < 0 or (box < 0).any():
        raise ValueError(f"caption does not fit: {text}")
    box[:] = paper
    box[y : y + glyph.height, x : x + glyph.width][np.asarray(glyph, dtype=bool)] = ink


def translate(label: int, source: np.ndarray, fonts: Path) -> np.ndarray:
    out = source.copy()
    compact = ImageFont.truetype(str(fonts / COMPACT), 12)
    regular = ImageFont.truetype(str(fonts / REGULAR), 12)
    if label in (15, 17):
        caption(out[1:15, 1:15], {15: "이", 17: "회"}[label], regular, 0, 1)
    elif label == 127:
        # Keep the separate level indicator and shared OK? graphic.
        caption(out[1:15, 17:79], "마이티 콤보", compact, 1, 3)
        caption(out[17:31, 9:55], "필살기", regular, 1, 3)
        # The next two pieces contain fragments of the following JP card title.
        out[16:32, 56:64] = 0
    elif label == 131:
        caption(out[1:-1, 1:-1], "배리어블 콤보", compact, 1, 3)
    elif label == 134:
        caption(out[1:-1, 1:-1], "캐릭터 카드", compact, 3, 1)
    elif label == 170:
        caption(out, "바람가르기", compact, 3, 0)
    elif label == 172:
        caption(out, "선", regular, 3, 0)
    else:
        raise ValueError("unknown label")
    return out


def encode(tile: np.ndarray) -> bytes:
    planes = (tile[:, None, :] >> np.arange(2)[None, :, None]) & 1
    return np.packbits(planes, axis=2).tobytes()


def rebuild(base: bytes, fonts: Path) -> bytes:
    if sha256(base).hexdigest() != T94:
        raise ValueError("expected T94")
    rom = bytearray(base)
    for label in COMMANDS:
        before = read_label(base, label)
        after = translate(label, before, fonts)
        for entry, pos, x, y in layout(base, label):
            data = encode(after[y : y + 8, x : x + 8])
            if data == base[pos : pos + 16]:
                continue
            # One tile is shared with the Lv.1 caption. Split only its
            # reference in 131, using the first free aligned F1 tail slot.
            if label == 131 and pos == BANK + 0xA5BB:
                pos = BANK + 0xFCEB
                if rom[pos : pos + 16] != b"\xff" * 16:
                    raise ValueError("occupied tail slot")
                word = struct.unpack_from("<H", rom, entry)[0]
                struct.pack_into(
                    "<H", rom, entry, (word & 0xE001) | ((0xFCEB - 11) // 16 << 1)
                )
            rom[pos : pos + 16] = data
        if not np.array_equal(read_label(rom, label), after):
            raise ValueError(f"tile mismatch in {label}")
    rom[-2:] = (sum(rom[:-2]) & 65535).to_bytes(2, "little")
    if sha256(rom).hexdigest() != T95:
        raise ValueError(
            "unexpected T95 output, check Galmuri font versions and rendering"
        )
    return bytes(rom)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--fonts", type=Path, default=Path(ROOT) / "fonts")
    args = parser.parse_args()
    result = rebuild(args.base.read_bytes(), args.fonts)
    with args.out.open("xb") as output:
        output.write(result)
    print(sha256(result).hexdigest())
