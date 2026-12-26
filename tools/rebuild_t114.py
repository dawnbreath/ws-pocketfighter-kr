"""Colour the small portraits of the select screen and three credits pictures.

Input is T113 and two private captures, pickled: the select screen (see
select_colours.py) and the pictures of rebuild_t112.py.
"""

import argparse
from hashlib import sha256
from pathlib import Path
import pickle
import struct

from asm import assemble
from class_table import hash16
from ending_colours import colour_distance, encode, load
import numpy as np
from opening_colours import FADE, PROBES, pixels
from rebuild_t112 import picture_data, source_sum
from rebuild_t113 import CODE, MORE, Room, T113, record
from select_colours import COUNT, FIRST, HIDDEN_ROW, LOW_FIRST, ROWS, encode_select

T114 = "69eff76819f64e3cb61b4dc17a8c14e0b06ef8f928b1dcff445aee61b624af3b"
PICTURE_SPEC = Path(__file__).parents[1] / "data/palettes/t114_pictures.txt"
SELECT = 0x0BF68C, 0x0BF840  # select.asm and the table of scenes
KEEP = 0x09EF2C, 0x09EF60  # select_keep.asm
SPACE = (0x09EF60, 0x0A0000), (0x0BF840, 0x0C0000), (0x32F7F0, 0x330000), (0x30F860, 0x310000)
MARK = 4  # of the twelve tiles of a hidden fighter
SCENES = 12


def patch(result: bytearray, at: int, old: str, new: bytes) -> None:
    before = bytes.fromhex(old)
    if result[at : at + len(before)] != before or len(new) != len(before):
        raise ValueError(f"unexpected code at {at:06X}")
    result[at : at + len(new)] = new


def select(result: bytearray, room: Room, capture: dict) -> None:
    scene = encode_select(capture)
    tables = room.put(scene["tables"])
    bank, at = record(room, scene)
    low, hidden = room.put(scene["low"]), room.put(scene["hidden"])
    code = bytes(result[slice(*CODE)])
    base = CODE[0] & 65535
    # mov si,TABLE; mov cx,SCENES; .scene: cmp bx,[cs:si]
    lookup = code.index(b"\xb9" + struct.pack("<H", SCENES) + bytes.fromhex("2e3b1c")) - 3
    table = struct.unpack_from("<H", code, lookup + 1)[0]
    scenes = code[table - base : table - base + 8 * SCENES]
    scenes += struct.pack("<4H", *scene["hashes"], bank, at)
    if len({scenes[i : i + 4] for i in range(0, len(scenes), 8)}) != SCENES + 1:
        raise ValueError("two scenes look alike")
    second = code.index(b"\xbe" + struct.pack("<H", 0x2000 + PROBES[1] * 16)) + 3
    if code[second] != 0xE8:
        raise ValueError("unexpected opening code")
    hash_at = base + second + 3 + struct.unpack_from("<h", code, second + 1)[0]
    old, new = scene["words"]
    hashes = [hash16(capture["hidden"][n][MARK * 16 :][:16]) for n in ("GOUKI", "DAN")]
    start, end = SELECT
    routine, labels = assemble("select", {
        "AT": start & 65535, "HASH": hash_at, "OLD": old & 0x1FFF, "NEW": new,
        "LOW_BANK": low[0], "LOW_TILES": low[1], "LOW_FIRST": LOW_FIRST,
        "LOW_COUNT": len(scene["low"]) // 32, "MARK": MARK, "HIDDEN_BANK": hidden[0],
        "GOUKI": hidden[1], "DAN": hidden[1] + 384,
        "GOUKI_HASH": hashes[0], "DAN_HASH": hashes[1],
        "RECORD": at, "RECORD_BANK": bank, "TABLES": tables[1], "TABLE_BANK": tables[0],
        "ROWS": len(ROWS), "FIRST": FIRST, "COUNT": COUNT, "HIDDEN_ROW": HIDDEN_ROW,
        "SHADE": 0xFD04 + FADE // 4 * 2, "SHIFT": FADE % 4 * 4,
    })[:2]  # fmt: skip
    each = routine.index(b"\x81\x3e" + struct.pack("<2H", 0xD0B6, at))
    data = routine + bytes(ROWS) + scenes
    if len(data) > end - start or set(result[start : start + len(data)]) != {255}:
        raise ValueError("no room for the select screen")
    result[start : start + len(data)] = data
    at = CODE[0] + second
    patch(result, at, code[second : second + 3].hex(),
          struct.pack("<BH", 0xE8, start - at - 3 & 65535))  # fmt: skip
    moved = (start & 65535) + len(routine) + len(ROWS)
    patch(result, CODE[0] + lookup, code[lookup : lookup + 6].hex(),
          struct.pack("<BHBH", 0xBE, moved, 0xB9, SCENES + 1))  # fmt: skip
    # xor ax,ax; mov ds,ax; cmp byte [ROUND],0; je; dec byte [ROUND]
    at = CODE[0] + code.index(bytes.fromhex("31c08ed8803ec3d000")) + 4
    patch(result, at, "803ec3d000",
          struct.pack("<BH", 0xE8, start + each - at - 3 & 65535) + b"\x90\x90")  # fmt: skip
    print(sum(len(d) for _, d in scene["parts"]) // 32, "tiles",
          len(data), "bytes of code")  # fmt: skip


def shorten(encoded: tuple, tiles: list, room: int) -> int:
    """One material for the cells that lose least, until the data fits."""
    masks, rows, palette = encoded[:3]
    losses = []
    for i, mask in enumerate(masks):
        if isinstance(mask, int):
            continue
        value, pick = pixels(tiles[i], 0), pixels(mask, 0)
        colours = np.array(palette[rows[i]]).reshape(4, 4)
        for k in range(4):
            if k or value.all():  # slot 0 cannot show pixel value 0
                loss = colour_distance(colours[k][value], colours[pick, value])
                losses.append((int(loss.sum()), i, k, int((loss > 0).sum())))
    changed, done = 0, set()
    for _, i, k, dots in sorted(losses):
        if len(picture_data(encoded)) <= room:
            break
        if i not in done:
            masks[i] = k
            done.add(i)
            changed += dots
    return changed


def resync(result: bytearray) -> None:
    """portraits.asm: the resync leaves the tiles alone that `each` writes."""
    # mov cx; .sprite: cmp byte [PORTRAIT_USED],0; je; test byte [bx+CTXMAP-0x180],15
    old = bytes.fromhex("f68780810f75")
    if result.count(old, 0x090000, 0x090751) != 1:
        raise ValueError("unexpected portrait code")
    at = result.index(old, 0x090000)
    start, end = KEEP
    code = assemble("select_keep", {"AT": start & 65535, "LOW_FIRST": LOW_FIRST})[0]
    if len(code) > end - start or set(result[start:end]) != {255}:
        raise ValueError("no room in bank 09")
    result[start : start + len(code)] = code
    result[at : at + 5] = struct.pack("<BH", 0xE8, start - at - 3 & 65535) + b"\x90\x90"


def pictures(result: bytearray, found: dict) -> None:
    for name, (materials, lines) in load(PICTURE_SPEC).items():
        p = found[name]
        args = p["words"], p["tiles"], p["shades"]
        encoded = encode(*args, lines, materials)
        key = struct.pack("<H", source_sum(p))
        entries = [a for a in range(*MORE, 10) if result[a : a + 2] == key
                   and result[a + 4 : a + 6] == struct.pack("<H", p["words"].shape[1])]  # fmt: skip
        if len(entries) != 1:
            raise ValueError("picture not found")
        # the new data goes to the place of the old
        at, bank = (struct.unpack_from("<H", result, entries[0] + i)[0] for i in (2, 8))
        start = end = (bank & 63) << 16 | at
        for _ in range(p["words"].size):
            end += 17 if result[end] & 128 else 1
        end += 416
        dots = encoded[4] + shorten(encoded, p["tiles"], end - start)
        data = picture_data(encoded)
        result[start:end] = b"\xff" * (end - start)
        result[start : start + len(data)] = data
        print(name, len(data), "bytes", dots, "dots with a near colour")


def build(rom: bytes, capture: dict, found: dict) -> bytes:
    if sha256(rom).hexdigest() != T113:
        raise ValueError("expected T113")
    result = bytearray(rom)
    room = Room(result)
    room.free = [list(s) for s in SPACE]
    pictures(result, found)
    select(result, room, capture)
    resync(result)
    struct.pack_into("<H", result, len(result) - 2, sum(result[:-2]) & 65535)
    digest = sha256(result).hexdigest()
    print(sum(b - a for a, b in room.free), "bytes left")
    print(digest, "matches T114" if digest == T114 else "differs from T114")
    return bytes(result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("t113", type=Path)
    p.add_argument("capture", type=Path)
    p.add_argument("pictures", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    capture = pickle.loads(a.capture.read_bytes())
    found = pickle.loads(a.pictures.read_bytes())
    a.output.write_bytes(build(a.t113.read_bytes(), capture, found))
