"""Extend T98 CTB4 entries from hash-locked Ryu and Ibuki battle drawings."""

import argparse
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import struct

import numpy as np
from PIL import Image, ImageDraw

from check_stage_frame import field
from class_table import HEADER, CONTEXT_RECORD, hash16, validate_table
from colour_layout import CLASS_PREFIX_BASE, CLASS_TABLE_BASE
from sharded_colour_table import context_prefix_index

T98 = "25b1e94441458bd2915ab5370d24a59f207afdc0a4709a96328bb77a9db76d21"
# Frame numbers count individual steps from regress.SEQ's fight marker.
POSES = {
    5: "03402a84274dfee08e07d1b1",
    11: "b3d7362a3b491feacb174068",
    14: "4a9c03652bfc9c68016fd7bd",
    25: "898d698469b5c93bdc3b0005",
    53: "b62707c1c7141c4cc3ad785e",
    67: "d57230d1f6591ce26ea39e18",
    111: "28277b7c3f468c972d0c815c",
    123: "fb70f45db35fdc2b246ac5ac",
    229: "ea09abe8dc9b065ae1c27150",
    233: "199990d52f20eb03f726b55b",
    237: "9c63ea0362432c80557a13bb",
    243: "da32649fe0ce5650ec330357",
    255: "807674be39c5b85849c57b93",
    295: "78ece21acc95e27636b10318",
    355: "9d207f4fc6c23b3aa6a04027",
}


def materials(n: int, shape: tuple[int, int]) -> np.ndarray:
    """Regions in right-facing crop coordinates. Zero keeps skin shades."""
    im = Image.new("L", shape[::-1])
    draw = ImageDraw.Draw(im)

    def region(group: int, *xy: int) -> None:
        if len(xy) == 4:
            draw.rectangle(xy, group)
        else:
            draw.polygon(xy, group)

    if n in (5, 11, 14, 25):
        # Hair, headband, gloves, white gi and belt.
        region(3, 0, 0, 28, 4, 21, 9, 9, 9, 7, 13, 0, 13)
        region(2, 0, 7, 10, 5, 24, 5, 24, 6, 10, 7, 0, 15)
        region(
            1,
            7,
            16,
            12,
            17,
            14,
            22,
            19,
            23,
            20,
            16,
            24,
            19,
            23,
            27,
            27,
            34,
            18,
            35,
            14,
            32,
            4,
            35,
            2,
            30,
            7,
            26,
        )
        region(2, 1, 17, 10, 17, 10, 24, 1, 25)
        region(2, 21, 15, 27, 15, 27, 27, 22, 26, 20, 21)
        region(3, 9, 27, 21, 26, 21, 29, 13, 30, 8, 29)
    elif n in (53, 67, 111, 123):
        dx = {53: 0, 67: 2, 111: 1, 123: 2}[n]
        region(2, 0, 0, 37, 13)
        region(2, 0, 13, 5, 35)
        region(
            0, 9 + dx, 10, 15 + dx, 8, 22 + dx, 9, 21 + dx, 14, 16 + dx, 15, 10 + dx, 13
        )
        region(3, 7 + dx, 13, 14 + dx, 14, 21 + dx, 15, 21 + dx, 17, 13 + dx, 17)
        region(1, 7, 17, 24, 17, 22, 24, 29 if n < 100 else 24, 33, 8, 34, 10, 25)
        region(0, 17 + dx, 17, 22 + dx, 17, 21 + dx, 21, 18 + dx, 23)
        region(3, 6, 18, 12, 23)
        region(3, 22, 21, 29, 17, 28, 22, 22, 25)
        region(3, 12, 24, 22, 26)
        region(2, 0, 35, 35, 39)
    elif n == 229:
        region(2, 0, 0, 27, 16)
        region(3, 2, 19, 13, 23)
        region(1, 1, 24, 14, 22, 21, 16, 23, 27, 26, 32, 14, 35, 4, 31)
        region(2, 13, 33, 27, 40)
    elif n == 233:
        region(2, 0, 0, 12, 29)
        region(0, 5, 14, 10, 14, 10, 21, 4, 22)
        region(3, 10, 14, 14, 22)
        region(1, 14, 10, 26, 11, 30, 21, 23, 29, 13, 28)
        region(2, 28, 12, 35, 23)
    elif n == 237:
        region(2, 0, 20, 30, 36)
        region(0, 19, 22, 26, 23, 28, 28, 19, 27)
        region(3, 24, 17, 33, 22)
        region(1, 12, 10, 18, 0, 25, 1, 32, 14, 23, 20, 14, 17)
        region(2, 31, 7, 37, 17)
    elif n in (243, 255):
        dy = 4 if n == 255 else 0
        region(2, 0, 0, 40, 21 + dy)
        region(0, 19, 21 + dy, 26, 20 + dy, 31, 24 + dy, 24, 26 + dy, 19, 24 + dy)
        region(3, 18, 25 + dy, 30, 28 + dy)
        region(
            1,
            12,
            29 + dy,
            30,
            28 + dy,
            36,
            36 + dy,
            46,
            43 + dy,
            32,
            44 + dy,
            22,
            40 + dy,
            11,
            45 + dy,
        )
        region(3, 19, 33 + dy, 26, 37 + dy)
        region(2, 32, 43 + dy, 54, 53)
        region(2, 20, 44 + dy, 26, 49 + dy)
    elif n in (295, 355):
        region(2, 0, 0, 30, 13, 28, 24, 22, 19, 20, 14, 13, 14, 11, 23, 6, 18)
        region(3, 10, 23, 20, 26)
        region(1, 5, 27, 34, 27, 34, 38, 22, 45, 10, 46, 5, 40)
        region(3, 8, 41, 14, 46)
        region(2, 0, 47, 26, 49)
    else:
        raise ValueError("unknown drawing")
    groups = np.asarray(im)
    return groups if n < 53 else groups[:, ::-1]


def decode(raw: bytes) -> np.ndarray:
    bits = np.unpackbits(np.frombuffer(raw, "u1").reshape(8, 2, 1), axis=2)
    return bits[:, 0] + 2 * bits[:, 1]


def encode(tile: np.ndarray) -> bytes:
    return np.packbits(
        (tile[:, None, :] >> np.arange(4)[None, :, None]) & 1, axis=2
    ).tobytes()


def flip(tile: np.ndarray, flags: int) -> np.ndarray:
    return tile[:: -1 if flags & 2 else 1, :: -1 if flags & 1 else 1]


def sprites(state: bytes, palette: int):
    ram = field(state, "RAM")
    count = int.from_bytes(field(state, "SpriteCountCache"), "little")
    for a, t, y, x in struct.iter_unpack(
        "BBBB", field(state, "SpriteTable")[: 4 * count]
    ):
        i = a + 256 * (t & 1) - 384
        if i >= 0 and 8 + (t >> 1 & 7) == palette:
            yield i, t >> 6, x, y, ram[0x3800 + i * 16 : 0x3810 + i * 16]


def eligible(src: np.ndarray) -> bool:
    ink = src[src != 0]
    return ink.size >= 10 and np.unique(ink).size >= 2


def proposals(state: bytes, n: int):
    rows = list(sprites(state, 12 if n < 53 else 13))
    canvas = np.zeros((264, 264), "u1")
    for _, f, x, y, raw in rows:
        src = flip(decode(raw), f)
        area = canvas[y : y + 8, x : x + 8]
        if np.any((area > 0) & (src > 0)):
            raise ValueError("overlapping drawing")
        area |= src
    yy, xx = np.where(canvas)
    crop = np.s_[yy.min() : yy.max() + 1, xx.min() : xx.max() + 1]
    if sha256(canvas[crop].tobytes()).hexdigest()[:24] != POSES[n]:
        raise ValueError(f"unexpected frame {n}")
    canvas[crop] = materials(n, canvas[crop].shape)
    for _, f, x, y, raw in rows:
        src = decode(raw)
        out = np.where(src, src + 4 * flip(canvas[y : y + 8, x : x + 8], f), 0)
        # Single-shade strokes also occur in the card hand border.
        if eligible(src):
            yield raw, encode(out)


def extend(blob: bytes, choices: dict[bytes, set[bytes]]) -> bytes:
    validate_table(blob)
    rows = list(CONTEXT_RECORD.iter_unpack(blob[6:-64]))
    protected = {r[1] for r in rows}
    for raw, options in choices.items():
        if raw in protected or len(options) != 1:
            continue
        output = next(iter(options))
        if not any(output[2::4] + output[3::4]):
            continue
        rows.append((hash16(raw), raw, 255, 0, output))
    data = (
        HEADER.pack(b"CTB4", len(rows))
        + b"".join(CONTEXT_RECORD.pack(*r) for r in sorted(rows))
        + blob[-64:]
    )
    validate_table(data)
    return data


def build(rom: bytes, frames: Path) -> bytes:
    if sha256(rom).hexdigest() != T98:
        raise ValueError("expected T98")
    result = bytearray(rom)
    choices = [defaultdict(set) for _ in range(16)]
    for n in POSES:
        for raw, out in proposals((frames / f"fight{n}.mcs").read_bytes(), n):
            choices[hash16(raw) >> 12][raw].add(out)
    added = 0
    for k, group in enumerate(choices):
        bank = (16 + k) << 16
        start = bank + CLASS_TABLE_BASE
        size = 70 + HEADER.unpack_from(rom, start)[1] * CONTEXT_RECORD.size
        blob = rom[start : start + size]
        data = extend(blob, group)
        added += (len(data) - size) // CONTEXT_RECORD.size
        index = context_prefix_index(data)
        for base in ([bank, 0xD0000] if k == 0 else [bank]):
            ptr = base + CLASS_TABLE_BASE
            if rom[ptr : ptr + len(data)] != blob.ljust(len(data), b"\xff"):
                raise ValueError("occupied bank")
            result[ptr : ptr + len(data)] = data
            ptr = base + CLASS_PREFIX_BASE
            result[ptr : ptr + len(index)] = index
    struct.pack_into("<H", result, len(result) - 2, sum(result[:-2]) & 65535)
    print(added, "new records", sha256(result).hexdigest())
    return bytes(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("t98", "frames", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    args.output.write_bytes(build(args.t98.read_bytes(), args.frames))
