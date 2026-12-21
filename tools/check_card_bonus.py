"""Branch from Ibuki's initial hand to compare solo and four-card plays."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import struct

import numpy as np
from PIL import Image

from check_card_battle import icon_changes, sequence
from rebuild_t95 import T94, T95, read_label
from regress import MCP, digest

# Slot numbers are one-based, starting at the left. The cursor advances after A.
ORDERS = ((1, 3, 4, 6), (3, 4, 6, 1), (4, 6, 1, 3), (6, 4, 3, 1))
BUTTONS = {"A": "a", "R": "right", "L": "left", "S": "start"}


def move_labels(rom: bytes) -> list[list[tuple[int, int]]]:
    """Return (base heading, move name) IDs for the twelve F4 selection lists."""
    bank = rom[0x340000:0x350000]
    starts = struct.unpack_from("<12H", bank, 0xBE6F)
    lists = []
    for start, end in zip(starts, (*starts[1:], 0xC0F3)):
        if start >= end or (end - start) % 8 != 1 or bank[end - 1] != 0xFF:
            raise ValueError("invalid move list boundary")
        entries = []
        for pos in range(start, end - 1, 8):
            if bank[pos] == 0xFF:
                raise ValueError("early move list terminator")
            entries.append((123 + bank[pos + 1], 144 + bank[pos + 2]))
        lists.append(entries)
    return lists


def routes() -> dict[str, str]:
    result = {}
    for order, keys in zip(ORDERS, ("ARAARA", "RRAARAA", "RRRARAARA", "LALLALALLA")):
        result[f"solo-{order[0]}"] = keys[: keys.index("A") + 1] + "S"
        result["four-" + "".join(map(str, order))] = keys
    return result


def capture(rom: Path, folder: Path, binary: Path, mednafen: Path) -> None:
    folder.mkdir()
    client = MCP(binary, folder, mednafen)
    launch = None
    try:
        client.call("bootstrap")
        game = dict(content_path=str(rom.resolve()), system="wswan")
        client.call("launch_plan", game)
        launch = client.call(
            "launch", dict(**game, display=False, sound=False, start_frozen=True)
        )["launch_id"]
        for action in sequence("ibuki")[:102:2]:
            if action[0] == "wait":
                client.call("step", dict(count=action[1], unit="frames"))
            else:
                client.call(
                    "tap",
                    dict(
                        buttons=[action[0]],
                        press_frames=action[1],
                        after_frames=action[2],
                    ),
                )
        hand = str(folder / "hand.mcs")
        client.call("save_state", dict(path=hand))
        for name, keys in routes().items():
            client.call("load_state", dict(path=hand))
            for key in keys + "AA":
                client.call(
                    "tap",
                    dict(
                        buttons=[BUTTONS[key]],
                        press_frames=4,
                        after_frames={"A": 80, "S": 60}.get(key, 30),
                    ),
                )
            client.call("step", dict(count=60, unit="frames"))
            state = str(folder / f"{name}.mcs")
            client.call("save_state", dict(path=state))
            client.call("screenshot", dict(save_path=str(folder / f"{name}.png")))
            client.call("load_state", dict(path=state))
            restored = folder / f"{name}-restore.png"
            client.call("screenshot", dict(save_path=str(restored)))
            if digest(restored) != digest(folder / f"{name}.png"):
                raise ValueError(f"restore mismatch in {name}")
    finally:
        try:
            if launch:
                client.call("stop", dict(launch_id=launch))
        finally:
            client.close()


def verify(before: np.ndarray, after: np.ndarray, labels: dict) -> None:
    if before.shape != (144, 224, 3) or after.shape != before.shape:
        raise ValueError("unexpected LCD size")
    mask = icon_changes(before, after, labels)
    if not np.array_equal(mask, (before != after).any(axis=2)):
        raise ValueError("unexpected changed pixels")


def check_readings(frames: dict[str, np.ndarray]) -> None:
    """Check equality patterns for the manually transcribed first two rows."""
    digits = {}
    for order, single in zip(ORDERS, [(4, 3), (1, 2), (3, 1), (1, 1)]):
        names = (f"solo-{order[0]}", "four-" + "".join(map(str, order)))
        for name, pair in zip(names, [single, (single[0] + 2, 7)]):
            for y, value in zip((40, 64), pair):
                glyph = frames[name][y : y + 14, 88:95].tobytes()
                if digits.setdefault(value, glyph) != glyph:
                    raise ValueError(f"inconsistent digit for {name} at row {y}")
    if len(set(digits.values())) != len(digits):
        raise ValueError("different values have identical digits")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("t94", "t95", "emucap", "mednafen", "out"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    paths = (args.t94, args.t95)
    if tuple(map(digest, paths)) != (T94, T95):
        parser.error("expected T94 and T95 in that order")
    tables = [move_labels(p.read_bytes()) for p in paths]
    if tables[0] != tables[1]:
        raise ValueError("move selection lists differ")
    print("Ibuki base headings and moves", tables[1][8])
    root = args.out.resolve()
    root.mkdir(parents=True)
    folders = [root / v for v in ("T94", "T95")]
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [
            pool.submit(capture, p, f, args.emucap, args.mednafen)
            for p, f in zip(paths, folders)
        ]
        for job in jobs:
            job.result()
    labels = {i: [read_label(p.read_bytes(), i) for p in paths] for i in (15, 17)}
    results = {}
    for name in routes():
        frames = []
        for folder in folders:
            with Image.open(folder / f"{name}.png") as image:
                frames.append(np.asarray(image.convert("RGB")))
        verify(*frames, labels)
        results[name] = frames[1]
        print(name, "matched both icons and all surrounding pixels")
    check_readings(results)


if __name__ == "__main__":
    main()
