"""Cold boot the T95 and T98 card routes and compare all six Tabasa captions."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

from rebuild_t98 import BANK, CAPTIONS, T95, T98
from regress import capture, digest
from wsgfx import tile2


def route() -> list:
    steps = [
        ["wait", 400],
        ["start", 4, 150],
        ["start", 4, 120],
        ["left", 4, 20],
        ["a", 4, 120],
        ["a", 4, 100],
    ]
    steps += [[key, 4, 30] for key in ("down", "left", "down", "right")]
    steps += [["a", 4, 120]] + [["a", 4, 100]] * 6 + [["a", 4, 35]] * 22
    steps += [
        ["wait", 220],
        ["wait", 140],
        ["a", 4, 80],
        ["a", 4, 80],
        ["left", 4, 30],
        ["left", 4, 30],
        ["a", 4, 80],
    ]
    steps += [["right", 4, 30]] * 3 + [["wait", 60]]
    for index, label in enumerate((207, 208, 209, 210, 212, 211)):
        steps.extend(
            [["right", 4, 30] if index else ["a", 4, 80], ["shot", str(label)]]
        )
    return steps


def mask(rom: bytes, label: int) -> np.ndarray:
    result = np.zeros((144, 224), dtype=bool)
    if label in CAPTIONS:
        command, _ = CAPTIONS[label]
        start = BANK + command
        ptr = int.from_bytes(rom[start + 7 : start + 9], "little")
        entry = BANK + ptr + 8
        word = int.from_bytes(rom[entry : entry + 2], "little")
        dx = int.from_bytes(rom[entry + 3 : entry + 4], "little", signed=True)
        result[24:32, 112 + dx : 120 + dx] = (
            np.asarray(tile2(rom, BANK + 11 + 16 * ((word & 0x1FFE) >> 1))) == 3
        )
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("t95", "t98", "emucap", "mednafen", "out"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    if (digest(args.t95), digest(args.t98)) != (T95, T98):
        parser.error("expected T95 and T98")
    args.out.mkdir(parents=True)
    folders = [args.out / "T95", args.out / "T98"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [
            pool.submit(capture, rom, folder, args.emucap, args.mednafen, route())
            for rom, folder in zip((args.t95, args.t98), folders)
        ]
        for job in jobs:
            if job.result()["status"] != "CAPTURED":
                raise RuntimeError("incomplete capture")
    rom = args.t98.read_bytes()
    for label in range(207, 213):
        frames = []
        for folder in folders:
            with Image.open(folder / f"{label}.png") as image:
                frames.append(np.asarray(image.convert("RGB")))
        expected = mask(rom, label)
        if not np.array_equal((frames[0] != frames[1]).any(-1), expected):
            raise ValueError(f"unexpected LCD changes in {label}")
        print(label, int(expected.sum()))


if __name__ == "__main__":
    main()
