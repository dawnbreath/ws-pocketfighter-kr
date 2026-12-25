"""Rebuild all eight battle backgrounds of T105 revision 8 from scaled pictures.

The input folder holds t_0.png to t_7.png (288 by 208, see stage_targets.py).
They derive from the Saturn disc and stay outside the repository.
"""

import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from multiprocessing import get_context
import os
from pathlib import Path
import struct

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np
from PIL import Image

from stage_encode import CAPACITY, COLUMNS, ROWS, install_low_tiles, write_stage
from stage_fit import ALL, Fit, lab, weights

T105 = "9f43424139009b50a48e989c42f4b300c4d585c59df644b9938efa50ac3f7a7b"
T106 = "e7e08889f6a1569ed45a5ea40a67c7309e2bda27b9f76395d258f769d13aceb8"
# stage: (seed, rounds, hue-weighted fit, weight of the 4 by 4 dot averages).
# Chosen by eye. A higher weight keeps the tone of a cell and hides cell edges.
CHOICE = {
    0: (1, 3, True, 6.0),
    1: (1, 3, True, 6.0),
    2: (5, 3, False, 6.0),
    3: (8, 3, True, 6.0),
    4: (5, 3, False, 6.0),
    5: (1, 3, True, 6.0),
    6: (1, 3, True, 6.0),
    7: (4, 3, True, 6.0),
}
# People and signs, in map pixels, with their weight in the fit.
FOCUS = {
    0: [
        (0, 64, 56, 104, 2),
        (248, 40, 288, 88, 2),
        (96, 146, 188, 176, 2),
        (112, 96, 176, 112, 1.6),
        (0, 104, 32, 128, 1.6),
        (240, 96, 288, 120, 1.6),
        (248, 144, 288, 168, 1.8),
        (8, 140, 30, 176, 1.5),
        (48, 150, 88, 168, 1.5),
        (88, 8, 176, 64, 1.6),
        (0, 24, 72, 64, 1.5),
    ],
    1: [
        (40, 152, 56, 176, 2.5),
        (116, 150, 132, 176, 2.5),
        (184, 144, 208, 178, 2),
        (208, 144, 232, 174, 2),
        (120, 36, 208, 76, 1.4),
        (160, 130, 184, 168, 1.8),
        (8, 64, 48, 104, 2),
        (40, 112, 88, 160, 1.4),
    ],
    2: [
        (150, 160, 184, 186, 2),
        (118, 52, 136, 72, 2),
        (160, 48, 192, 78, 1.5),
        (104, 34, 116, 54, 1.5),
        (200, 152, 232, 176, 3),
        (0, 144, 96, 208, 1.2),
    ],
    3: [
        (16, 144, 36, 182, 4),
        (36, 120, 56, 146, 3.5),
        (216, 92, 232, 116, 3.5),
        (64, 112, 80, 130, 2),
        (128, 96, 192, 120, 1.8),
        (84, 136, 104, 148, 2),
        (112, 144, 150, 180, 1.5),
        (188, 104, 232, 136, 3),
        (112, 152, 152, 176, 2.5),
        (160, 144, 184, 180, 2),
        (208, 136, 240, 160, 1.6),
    ],
    4: [
        (16, 150, 40, 180, 2.5),
        (48, 142, 72, 174, 2),
        (76, 136, 112, 162, 2),
        (84, 92, 130, 124, 2.2),
        (164, 120, 200, 154, 1.8),
        (268, 126, 288, 148, 2),
        (112, 144, 144, 164, 1.8),
        (132, 144, 160, 180, 2.5),
        (112, 164, 152, 180, 2),
        (168, 8, 256, 112, 1.5),
        (0, 176, 288, 200, 1.4),
    ],
    5: [
        (92, 148, 126, 180, 1.8),
        (154, 150, 178, 178, 1.8),
        (118, 140, 160, 172, 1.4),
        (92, 140, 120, 168, 2),
        (174, 152, 200, 178, 2.5),
        (52, 124, 80, 152, 3),
        (0, 0, 288, 72, 1.7),
    ],
    6: [
        (120, 128, 144, 148, 2),
        (176, 112, 186, 134, 1.5),
        (156, 152, 196, 174, 2.5),
        (200, 8, 288, 72, 1.6),
        (200, 96, 288, 176, 1.6),
        (96, 48, 144, 112, 1.5),
        (88, 24, 200, 136, 1.5),
    ],
    7: [
        (18, 148, 46, 170, 2),
        (68, 144, 212, 172, 2.2),
        (64, 30, 104, 92, 1.6),
        (248, 138, 280, 170, 1.4),
        (184, 48, 232, 168, 2),
        (104, 40, 152, 80, 2.2),
        (64, 168, 216, 200, 2),
    ],
}
# stage_light.asm: test a map column that the camera never clears.
LIGHT_TEST = 0x37FF73


def fit(stage: int, picture: np.ndarray):
    seed, rounds, hue, tone = CHOICE[stage]
    weight = weights()
    weight[15:23] *= 1.25
    for x0, y0, x1, y1, k in FOCUS[stage]:
        weight[y0 // 8 : -(-y1 // 8), x0 // 8 : -(-x1 // 8)] *= k
    if hue:
        cells = lab(picture, 1.5).reshape(ROWS, 8, COLUMNS, 8, 3)
        flat = cells.std((1, 3)).sum(-1)
        weight *= 1 + 1.5 * np.exp(-((flat / 6) ** 2))
    f = Fit(
        picture,
        weight,
        CAPACITY[stage],
        seed=seed,
        lam=tone,
        chroma=1.5 if hue else 1.0,
    )
    f.run(rounds, 5)
    grid = lambda v: np.asarray(v).reshape(ROWS, COLUMNS)
    return f.Q.reshape(-1, 8, 8), ALL[f.P], grid(f.q), grid(f.f), grid(f.p)


def build(rom: bytes, folder: Path, jobs: int = 4) -> bytes:
    if sha256(rom).hexdigest() != T105:
        raise ValueError("expected T105 revision 8")
    pictures = [
        np.asarray(Image.open(folder / f"t_{s}.png").convert("RGB")) for s in range(8)
    ]
    result = bytearray(rom)
    install_low_tiles(result)
    with ProcessPoolExecutor(jobs, mp_context=get_context("spawn")) as pool:
        for stage, parts in enumerate(pool.map(fit, range(8), pictures)):
            write_stage(result, stage, *parts)
    if result[LIGHT_TEST : LIGHT_TEST + 5] != bytes.fromhex("f606011020"):
        raise ValueError("unexpected lighting hook")
    result[LIGHT_TEST + 2] = 0x11
    struct.pack_into("<H", result, len(result) - 2, sum(result[:-2]) & 65535)
    digest = sha256(result).hexdigest()
    print(
        digest,
        "matches T106 revision 5" if digest == T106 else "differs from T106 revision 5",
    )
    return bytes(result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("t105", type=Path)
    p.add_argument("pictures", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    a.output.write_bytes(build(a.t105.read_bytes(), a.pictures))
