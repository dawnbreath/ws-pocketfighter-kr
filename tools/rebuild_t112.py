"""Colour the ending, prologue and credits pictures.

Input is T111 and the captured pictures (private): a pickle with name ->
words (map cells), tiles (their 2bpp patterns), shades (levels per palette).
The masks and colours of data/palettes/t112.txt go to banks 0A and 0B.
"""

import argparse
from hashlib import sha256
from pathlib import Path
import pickle
import struct

from asm import assemble
from class_table import hash16
from ending_colours import ROWS, encode, load
from fighter_contexts import T105_CONTEXTS
from portrait_colours import FIGHTERS
from pose_colours import read
from rebuild_t105 import plain
from rebuild_t108 import FIGHTER_ROWS
from rebuild_t109 import shown
from rebuild_t111 import CODE, RESYNC, T111
from stage_encode import HOOK_BANKS

T112 = "5a5561e850ad7db6a6866d4312419e3441a64ff6ba9d99036e1d71dd3a7c2dbc"
FLAG = 0x4E6
OLD_TEST, NEW_TEST = bytes.fromhex("f606111020"), bytes.fromhex("f60686d020")
TESTS = {0x03F8, 0x0743}  # hook banks; the others are single
SINGLE = (0x090160, 0x37FF73)
SPEC = Path(__file__).parents[1] / "data/palettes/t112.txt"
AT = 0xE080  # pictures.asm in bank 0B, talk.asm in bank 09
CALL = 0x4D7  # call 3000:0 in portrait_stub.asm
SPACE = {0x0B: (0x4010, AT), 0x0A: (0x8000, 0x10000)}
TALK = 0x02D180  # colours of the talk's poses, up to the end of bank 02
STUBS = 0x3FFF00  # talk_stubs.asm
ROOM = 0xE0  # ready_tiles.asm
COLOUR_AT = {5: ("81c60038", "03368cd0"), 14: ("81c70070", "033e8ed0")}
UNKNOWN = AT + 8  # talk.asm
MARK_CELLS = (5, 9), (7, 15)  # map row (from the top of the picture), column


def flag(result: bytearray) -> None:
    """One test for a battle map, for every hook."""
    code = assemble("battle_map")[0]
    old, new = (assemble("menu_tiles", d)[0] for d in ({}, {"MAP_FLAG": 1}))
    for k in HOOK_BANKS:
        base = k << 16
        if set(result[base + FLAG : base + FLAG + 0x1A]) != {255}:
            raise ValueError("no room for the map test")
        result[base + FLAG : base + FLAG + len(code)] = code
        at = base + RESYNC
        if result[at : at + 0x30] != old.ljust(0x30, b"\xff"):
            raise ValueError("unexpected resync code")
        result[at : at + len(new)] = new
    for at in [(k << 16) + t for k in HOOK_BANKS for t in TESTS] + [*SINGLE]:
        if result[at : at + 5] != OLD_TEST:
            raise ValueError(f"unexpected map test at {at:06X}")
        result[at : at + 5] = NEW_TEST


def picture_data(encoded: tuple) -> bytes:
    masks, rows, palette = encoded[:3]
    data = bytearray()
    for mask, row in zip(masks, rows):
        if isinstance(mask, int):
            data.append(ROWS[row] | mask << 4)
        else:
            data += bytes([ROWS[row] | 128]) + mask
    return bytes(data) + struct.pack("<208H", *sum(palette, []))


def source_sum(picture: dict) -> int:
    """The sum that pictures.asm takes over the map words and tiles."""
    total = 0
    for word, tile in zip(picture["words"].ravel(), picture["tiles"]):
        total = total + int(word) & 65535
        for part in struct.unpack("<8H", tile):
            total = total + part & 65535
            total = (total << 1 | total >> 15) & 65535
    return total


def mark(picture: dict) -> int:
    cols = picture["words"].shape[1]
    left = 0 if cols == 28 else 3
    a, b = (hash16(picture["tiles"][y * cols + x - left]) for y, x in MARK_CELLS)
    return ((a << 1 | a >> 15) & 65535) ^ b


def loop(result: bytearray) -> None:
    """The loop of the talk prepares the tiles before it shows the sprites."""
    code, labels = assemble("talk_stubs", {"AT": STUBS & 65535, "TALK_CODE": AT})[:2]
    if set(result[STUBS : STUBS + len(code)]) != {255}:
        raise ValueError("no room for the stubs")
    result[STUBS : STUBS + len(code)] = code
    second = code.index(bytes.fromhex("ea e0 8e 00 40")) + 5
    for at, old, to in (
        (0x35A716, "9ae08e0040", STUBS),
        (0x35A721, "9a35ae0050", STUBS + second),
    ):
        if result[at : at + 5] != bytes.fromhex(old):
            raise ValueError("unexpected loop")
        result[at : at + 5] = struct.pack("<BHH", 0x9A, to & 65535, 0xF000)
    old, new = (assemble("ready_tiles", d)[0] for d in ({}, {"STEP": 0xD089}))
    if len(new) > ROOM:
        raise ValueError("ready_tiles.asm is too long")
    for k in HOOK_BANKS:
        at = (k << 16) + CODE
        if result[at : at + ROOM] != old.ljust(ROOM, b"\xff"):
            raise ValueError("unexpected sprite hook")
        result[at : at + len(new)] = new


def talk(result: bytearray, poses: dict) -> bytes:
    """talk.asm, linked with portraits.asm, and its table of tiles in bank 02."""
    rows = sorted(
        (hash16(raw), T105_CONTEXTS[actor], out)
        for actor, tiles in poses.items()
        for raw, (out, _) in tiles.items()
        if out != plain(raw) and shown(result, raw, T105_CONTEXTS[actor]) is None
    )
    n, at = len(rows), TALK & 65535
    table = struct.pack(f"<{n}H", *[h for h, *_ in rows]) + bytes(c for _, c, _ in rows)
    table += b"".join(out for *_, out in rows)
    if len(table) > 65536 - at or set(result[TALK : TALK + len(table)]) != {255}:
        raise ValueError("no room for the talk")
    result[TALK : TALK + len(table)] = table
    print(n, "tiles for the talk")
    bank = bytes(result[0x090000:0x0A0000])
    wanted = {
        "OWNERS": bytes.fromhex("e40430e4c1e009"),
        "FIGHTERS": bytes.fromhex("e4c2508a1e3b82"),
        "CONTEXTS": bytes(T105_CONTEXTS[f] for f in FIGHTERS),
        "PLAIN": bytes.fromhex("5f31c08ed8b90800"),  # after the last search
        "HASH": bytes.fromhex("ad89c2adc1c203"),
        "COLOUR": bytes.fromhex("89dec1e60481c6003889df"),
    }
    if any(bank.count(v) != 1 for v in wanted.values()):
        raise ValueError("unexpected portrait code")
    places = {k: bank.index(v) for k, v in wanted.items()}
    result[0x090000 + places["PLAIN"]] = 0xE9
    jump = UNKNOWN - places["PLAIN"] - 3 & 65535
    struct.pack_into("<H", result, 0x090001 + places["PLAIN"], jump)
    at = 0x090000 + places["COLOUR"]
    for i, (old, new) in COLOUR_AT.items():  # work on any tiles
        if result[at + i : at + i + 4] != bytes.fromhex(old):
            raise ValueError("unexpected colour routine")
        result[at + i : at + i + 4] = bytes.fromhex(new)
    loop(result)
    defines = {
        "AT": AT,
        "FIGHTER_ROWS": FIGHTER_ROWS,
        "TALK_COUNT": n,
        "TALK_HASHES": TALK & 65535,
        "TALK_CONTEXTS": (TALK & 65535) + 2 * n,
        "TALK_TILES": (TALK & 65535) + 3 * n,
    }
    return assemble("talk", {**defines, **places})[0]


def pictures(result: bytearray, found: dict, poses: dict) -> None:
    spec = load(SPEC)
    if set(spec) != set(found):
        raise ValueError("other pictures than in t112.txt")
    free = {bank: start for bank, (start, _) in SPACE.items()}
    table, marks = b"", []
    for name, picture in found.items():
        materials, lines = spec[name]
        words = picture["words"]
        data = picture_data(
            encode(words, picture["tiles"], picture["shades"], lines, materials)
        )
        bank = next(b for b in free if free[b] + len(data) <= SPACE[b][1])
        at = (bank << 16) + free[bank]
        if set(result[at : at + len(data)]) != {255}:
            raise ValueError("occupied bank")
        result[at : at + len(data)] = data
        cols = words.shape[1]
        left = 0x1880 + (0 if cols == 28 else 6)
        table += struct.pack(
            "<5H", source_sum(picture), free[bank], cols, left, 0xC0 | bank
        )
        marks.append(mark(picture))
        free[bank] += len(data)
    if len(set(marks)) != len(marks):
        raise ValueError("two pictures look alike")
    defines = {
        "AT": AT,
        "PICTURES": len(marks),
        "MARK_A": MARK_CELLS[0][0] * 64 + MARK_CELLS[0][1] * 2,
        "MARK_B": MARK_CELLS[1][0] * 64 + MARK_CELLS[1][1] * 2,
        "ROOM": 0x10000 - AT - 12 * len(marks),
    }
    size = len(assemble("pictures", {**defines, "TABLE": 0xF000, "MARKS": 0xF000})[0])
    defines |= {"TABLE": AT + size, "MARKS": AT + size + len(table)}
    code = assemble("pictures", defines)[0]
    code += table + struct.pack(f"<{len(marks)}H", *marks)
    print(len(code), "bytes of code and tables; data ends", free)
    for bank, part in (0x0B, code), (0x09, talk(result, poses)):
        at = (bank << 16) + AT
        if set(result[at : at + len(part)]) != {255}:
            raise ValueError("occupied bank")
        result[at : at + len(part)] = part
    for k in HOOK_BANKS:
        at = (k << 16) + CALL
        if result[at : at + 5] != bytes.fromhex("9a00000030"):
            raise ValueError("unexpected portrait stub")
        struct.pack_into("<H", result, at + 1, AT)


def build(rom: bytes, found: dict, poses: dict) -> bytes:
    if sha256(rom).hexdigest() != T111:
        raise ValueError("expected T111")
    result = bytearray(rom)
    flag(result)
    pictures(result, found, poses)
    struct.pack_into("<H", result, len(result) - 2, sum(result[:-2]) & 65535)
    digest = sha256(result).hexdigest()
    print(digest, "matches T112" if digest == T112 else "differs from T112")
    return bytes(result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("t111", type=Path)
    p.add_argument("pictures", type=Path)
    p.add_argument("poses", type=Path, help="talk_colours.py output")
    p.add_argument("output", type=Path)
    a = p.parse_args()
    found = pickle.loads(a.pictures.read_bytes())
    a.output.write_bytes(build(a.t111.read_bytes(), found, read(a.poses)))
