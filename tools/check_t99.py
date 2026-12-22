"""Cold capture and paired comparison of the opening Ryu vs Ibuki battle."""

import argparse
from pathlib import Path
import csv
import struct
import numpy as np
from PIL import Image

from check_stage_frame import field
from rebuild_t99 import sprites, flip, decode
from regress import MCP, SEQ


def capture(rom: Path, directory: Path, binary: Path, mednafen: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    c = MCP(binary, directory.resolve(), mednafen)
    lid = None
    try:
        c.call("bootstrap")
        a = dict(content_path=str(rom.resolve()), system="wswan")
        c.call("launch_plan", a)
        lid = c.call(
            "launch", dict(**a, display=False, sound=False, start_frozen=True)
        )["launch_id"]
        for action in SEQ:
            if action[0] == "wait":
                c.call("step", dict(count=action[1], unit="frames"))
            elif action[0] == "shot":
                if action[1] == "fight":
                    break
                c.call(
                    "screenshot",
                    dict(save_path=str(directory.resolve() / (action[1] + ".png"))),
                )
            else:
                c.call(
                    "tap",
                    dict(
                        buttons=[action[0]],
                        press_frames=action[1],
                        after_frames=action[2],
                    ),
                )
        for n in range(360):
            if n:
                c.call("step", dict(count=1, unit="frames"))
            p = directory.resolve() / f"fight{n}"
            c.call("screenshot", dict(save_path=str(p.with_suffix(".png"))))
            c.call("save_state", dict(path=str(p.with_suffix(".mcs"))))
    finally:
        if lid is not None:
            c.call("stop", {"launch_id": lid})
        c.close()


def compare(old: Path, new: Path, out: Path) -> None:
    def pixels(root: Path, name: str) -> np.ndarray:
        return np.asarray(Image.open(root / (name + ".png")).convert("RGB"))

    for action in SEQ:
        if action[0] == "shot" and action[1] != "fight":
            np.testing.assert_array_equal(
                pixels(old, action[1]), pixels(new, action[1])
            )
    with out.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "frame",
                "lcd_changed",
                "ryu_before",
                "ryu_after",
                "ibuki_before",
                "ibuki_after",
                "staging_bytes_changed",
                "effect_pixels_changed",
            ]
        )
        prev = np.zeros((144, 224), bool)
        previous_ram = None
        for n in range(360):
            name = f"fight{n}"
            states = [(root / (name + ".mcs")).read_bytes() for root in (old, new)]
            ram = [field(s, "RAM") for s in states]
            for start, end in [(0x3800, 0x4000), (0xFE00, 0x10000)]:
                if ram[0][start:end] != ram[1][start:end]:
                    raise ValueError(f"RAM mismatch {n} {start:x}")
            delta = np.any(pixels(old, name) != pixels(new, name), axis=2)
            counts = []
            for pal in (12, 13):
                before, after = [list(sprites(s, pal)) for s in states]
                if before != after:
                    raise ValueError(f"sprite mismatch {n}")
                for r in ram:
                    counts.append(
                        sum(
                            (r[k + 2] | r[k + 3]).bit_count()
                            for i, *_ in before
                            for k in range(0x7000 + i * 32, 0x7020 + i * 32, 4)
                        )
                    )
                if counts[-1] < counts[-2]:
                    raise ValueError(f"lost high-plane pixels {n}")
            # At a transition the LCD can include the preceding latched sprites.
            masks = np.zeros((2, 264, 264), bool)
            for suffix in ("", "1"):
                count = int.from_bytes(
                    field(states[0], "SpriteCountCache" + suffix), "little"
                )
                data = field(states[0], "SpriteTable" + suffix)[: 4 * count]
                if data != field(states[1], "SpriteTable" + suffix)[: 4 * count]:
                    raise ValueError(f"sprite cache changed {n}")
                for a, t, y, x in struct.iter_unpack("BBBB", data):
                    i = a + 256 * (t & 1) - 384
                    if i < 0:
                        continue
                    tile = ram[0][0x3800 + i * 16 : 0x3810 + i * 16]
                    effect = (t >> 1 & 7) not in (4, 5)
                    masks[int(effect), y : y + 8, x : x + 8] |= (
                        flip(decode(tile), t >> 6) > 0
                    )
                    if effect and previous_ram is not None:
                        prior = previous_ram[0x3800 + i * 16 : 0x3810 + i * 16]
                        masks[1, y : y + 8, x : x + 8] |= (
                            flip(decode(prior), t >> 6) > 0
                        )
            previous_ram = ram[0]
            body, effect = masks[:, :144, :224]
            other = delta & ~(body | prev)
            if (other & ~effect).any():
                raise ValueError(f"non-sprite change {n}")
            prev = body
            staged = sum(
                x != y for x, y in zip(ram[0][0x500:0xD00], ram[1][0x500:0xD00])
            )
            writer.writerow([n, int(delta.sum()), *counts, staged, int(other.sum())])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(required=True)
    for func in (capture, compare):
        parser = commands.add_parser(func.__name__)
        for key in func.__annotations__:
            if key != "return":
                parser.add_argument(key, type=Path)
        parser.set_defaults(run=func)
    opts = vars(p.parse_args())
    opts.pop("run")(**opts)
