"""List source tiles drawn outside fights, so T105 leaves their shared rows alone.

Usage: HOST.so T104.ws OUTPUT.csv ROUTE, with ROUTE 0..11 (run them in parallel).
0-3 replay card bonus routes, 4 a card battle, 5-11 seeded menu exploration.
"""

from collections import Counter
import ctypes as c
import os
from pathlib import Path
import random
import struct
import sys

import numpy as np

from capture_t101 import catalogue_palettes, field

KEYS = dict(a="a", b="b", left="l", right="r", up="u", down="d", start="s")
CHOICES = ["a", "a", "a", "start", "down", "right", "left", "up", "b"]


def explore(lib, rom: Path, route: int) -> tuple[Counter, Counter]:
    from check_card_battle import sequence
    from check_card_bonus import BUTTONS, routes

    if not lib.boot(os.fsencode(rom)):
        raise ValueError("ROM load failed")
    lib.retro_get_memory_data.restype = c.c_void_p
    lib.retro_serialize_size.restype = c.c_size_t
    fighters = {
        struct.pack("<16H", *[int(v, 16) for v in p])
        for p in catalogue_palettes().values()
    }
    screen, team = Counter(), Counter()

    def state():
        s = c.create_string_buffer(lib.retro_serialize_size())
        if not lib.retro_serialize(s, len(s)):
            raise ValueError("snapshot failed")
        return s.raw

    def look():
        s = state()
        r = c.string_at(lib.retro_get_memory_data(2), 65536)
        a = field(s, "FrameWhichActive")[0]
        n = np.frombuffer(field(s, "SpriteCountCache"), "<u4")[a]
        table = np.frombuffer(field(s, "SpriteTable"), "u1").reshape(2, 128, 4)[a, :n]
        for slot, flags, _, _ in table.astype(int):
            if slot < 128:
                continue
            at = 0x3800 + 16 * (slot - 128)
            row = flags & 15
            if row not in (9, 11):
                screen[r[at : at + 16]] += 1
            elif r[0xFF80 if row == 9 else 0xFFA0 :][:32] not in fighters:
                team[r[at : at + 16]] += 1

    def step(n, key=""):
        mask = sum(1 << "by-sudlra".index(k) for k in key)
        while n > 0:
            lib.step(min(n, 9), mask)
            n -= 9
            look()

    def run(actions):
        for a in actions:
            if a[0] == "wait":
                step(a[1])
            elif a[0] != "shot":
                step(a[1], KEYS[a[0]])
                step(a[2])

    if route < 4:
        run(sequence("ibuki")[:102:2])
        hand = state()
        for keys in list(routes().values())[route::4]:
            lib.retro_unserialize(hand, len(hand))
            run(
                [[BUTTONS[k], 4, {"A": 80, "S": 60}.get(k, 30)] for k in keys + "AA"]
                + [["wait", 400]]
            )
    elif route == 4:
        run(sequence("ryu") + [["a", 4, 60]] * 60)
    else:
        rng = random.Random(route)
        step(400)
        title = state()
        for _ in range(6):
            lib.retro_unserialize(title, len(title))
            run([["start", 4, 150]])
            for _ in range(70):
                run([[rng.choice(CHOICES), 4, rng.choice([20, 40, 90])]])
    return screen, team


if __name__ == "__main__":
    host, rom, output, route = sys.argv[1:]
    found = explore(c.CDLL(host), Path(rom), int(route))
    with open(output, "w") as stream:
        for kind, tiles in zip(("screen", "team"), found):
            for raw, n in sorted(tiles.items()):
                stream.write(f"{kind},{raw.hex()},{n}\n")
