"""Replay two card battles and check the exact T94 to T95 LCD differences."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

from rebuild_t95 import T94, T95, read_label
from regress import capture, digest

PALETTE = np.array(
    [(153, 136, 204), (187, 170, 221), (204, 204, 238), (255, 255, 255)],
    dtype=np.uint8,
)


def sequence(fighter: str) -> list:
    start = [["wait", 400], ["start", 4, 150], ["start", 4, 120], ["left", 4, 20]]
    story = [["a", 4, 120]] + [["a", 4, 100]] * 6 + [["a", 4, 35]] * 22
    deal = [["wait", 220], ["wait", 140]]
    if fighter == "ryu":
        actions = start + story + deal + [["a", 4, 80]] * 7 + [["wait", 60]] * 14
    elif fighter == "ibuki":
        moves = ["down", "left", "right", "right", "right", "down"]
        select = story[:2] + [[key, 4, 30] for key in moves]
        hand = [["a", 4, 80]] * 2 + [["left", 4, 30]] * 2 + [["a", 4, 80]]
        actions = start + select + story + deal + hand + [["right", 4, 30]] * 5
        actions += [["left", 4, 30], ["a", 4, 80]] + [["right", 4, 30]] * 2
    else:
        raise ValueError("unknown fighter")
    return [step for i, action in enumerate(actions) for step in (action, ["shot", str(i)])]


def icon_changes(before: np.ndarray, after: np.ndarray, labels: dict) -> np.ndarray:
    expected = np.zeros((144, 224), dtype=bool)
    for label, y in [(15, 40), (17, 88)]:
        box = np.s_[y : y + 16, 104:120]
        old, new = labels[label]
        for frame, tiles in [(before, old), (after, new)]:
            if not np.array_equal(frame[box], PALETTE[tiles]):
                raise ValueError(f"wrong icon {label}")
        expected[box] = old != new
    return expected


def verify_frame(
    before: np.ndarray, after: np.ndarray, labels: dict, fighter: str, index: int
) -> int:
    if before.shape != (144, 224, 3) or after.shape != before.shape:
        raise ValueError("unexpected LCD size")
    expected = np.zeros((144, 224), dtype=bool)
    if fighter == "ryu" and 41 <= index <= 55:
        expected = icon_changes(before, after, labels)
    elif fighter == "ibuki" and index == 55:
        box = np.s_[16:32, 88:136]
        old, new = labels[170]
        for frame, tiles in [(before, old), (after, new)]:
            ink = (frame[box] == (255, 255, 204)).all(axis=2)
            if not np.array_equal(ink, tiles == 3):
                raise ValueError("wrong move caption")
        expected[box] = old != new
    if not np.array_equal(expected, (before != after).any(axis=2)):
        raise ValueError("unexpected changed pixels")
    return int(expected.sum())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("t94", "t95", "emucap", "mednafen", "out"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    paths = (args.t94, args.t95)
    if tuple(map(digest, paths)) != (T94, T95):
        parser.error("expected T94 and T95 in that order")
    args.out.mkdir(parents=True)
    roms = [path.read_bytes() for path in paths]
    labels = {i: [read_label(rom, i) for rom in roms] for i in (15, 17, 170)}
    runs = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for fighter in ("ryu", "ibuki"):
            for path, version in zip(paths, (94, 95)):
                folder = args.out / f"{fighter}{version}"
                runs[folder] = pool.submit(
                    capture, path, folder, args.emucap, args.mednafen, sequence(fighter)
                )
    for fighter in ("ryu", "ibuki"):
        steps = sequence(fighter)
        folders = [args.out / f"{fighter}{v}" for v in (94, 95)]
        for folder in folders:
            report = runs[folder].result()
            if report["status"] != "CAPTURED":
                raise RuntimeError("incomplete capture")
        for i in range(len(steps) // 2):
            frames = []
            for folder in folders:
                with Image.open(folder / f"{i}.png") as image:
                    frames.append(np.asarray(image.convert("RGB")))
            count = verify_frame(*frames, labels, fighter, i)
            print(fighter, i, count)


if __name__ == "__main__":
    main()
