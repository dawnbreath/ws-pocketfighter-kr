"""Colour the opening film, the title and the small Felicia before it.

Input is T112 and two private captures, pickled: the film (see
opening_colours.py) and five more ending pictures (see rebuild_t112.py).
"""

import argparse
from hashlib import sha256
from pathlib import Path
import pickle
import struct

from asm import assemble
from capture_t101 import catalogue_palettes
from fighter_contexts import T105_CONTEXTS
from ending_colours import encode, load
from opening_colours import PROBES, encode_all
from rebuild_t105 import plain
from rebuild_t109 import shown
from rebuild_t108 import GROUPS
from rebuild_t111 import RESYNC
from rebuild_t112 import T112, mark, picture_data, source_sum
from stage_encode import HOOK_BANKS

T113 = "b9dd2a4f521a74aea45299d3b1c63b8bb6443e47c21b5522e725bff195d59519"
CODE = 0x0BDBD0, 0x0BE080  # opening.asm, before pictures.asm
PICTURES = 0x0BE080
BLANK = 0x0BE700, 0x0BE880  # blank_screen.asm
DEMO = 0x0BE880, 0x0BE900  # demo_names.asm
LEAVING = 0x0BE900, 0x0BE9A0  # picture_end.asm
DEMO_CALL, DEMO_GAPS = 0x720, (0xD72, 0x7F4)
CALL = 0x0BE080, bytes.fromhex("e8")  # call find in pictures.asm
SKIP = 0xD0C0
QUIET = 0xD0C5
SCENE = 0xD0BF
BATCHES, TURN, DEMO_ON, BASES = 0xD0C8, 0xD0CA, 0xD0CF, 0xD0F4
FRAME = 0xD104
SIDES = 0x0BE9A0, 0x0BEA20  # picture_sides.asm
MORE = 0x0BEA20, 0x0BEBA0  # the table of all pictures
MORE_SPACE = (0x04E000, 0x050000), (0x0BEBA0, 0x0C0000), (0x09E300, 0x0A0000)
PICTURE_SPEC = Path(__file__).parents[1] / "data/palettes/t113_pictures.txt"
RANKING = 0x090760  # ranking.asm, free space after the code of portraits.asm
RANKING_BASE = GROUPS[3][0] - 131
ROW, NEUTRAL, ROW_GAPS = 0x133, 0xFFE6, (0x8D6, 0x8F6, 0xDF8)  # neutral_row.asm
BATCH = 0x17F2  # gap of 14 bytes
BATCH_ENDS = 0x38E, 0x39A
STUB, STUB_ROOM = 0x8CA, 12  # gap in the colour hook
ROWS = 0xF5  # three nops before its 16 palette rows
# Gaps of the original ROM, and the end of bank 0A
SPACE = (
    (0x031800, 0x034000), (0x039C00, 0x03C000), (0x03DC00, 0x040000),
    (0x045C00, 0x048000), (0x041C00, 0x044000), (0x035C00, 0x038000),
    (0x049C00, 0x04C000), (0x0AE600, 0x0B0000), (0x02E200, 0x030000),
)  # fmt: skip
FELICIA_TILES = 22


class Room:
    def __init__(self, result: bytearray):
        self.result, self.free = result, [list(s) for s in SPACE]

    def put(self, data: bytes) -> tuple:
        """Store data within one bank; its bank for port C2 and its offset."""
        fits = [s for s in self.free if s[1] - s[0] >= len(data)]
        if not fits:
            raise ValueError("no room for the film")
        place = min(fits, key=lambda s: s[1] - s[0])
        at = place[0]
        if set(self.result[at : at + len(data)]) != {255}:
            raise ValueError(f"occupied at {at:06X}")
        self.result[at : at + len(data)] = data
        place[0] += len(data)
        return 0xC0 | at >> 16, at & 65535


def size(scene: dict) -> int:
    return sum(len(d) for _, d in scene["parts"] if isinstance(d, bytes))


def record(room: Room, scene: dict) -> tuple:
    copies = b""
    for at, data in scene["parts"]:
        if isinstance(data, tuple):  # plain tiles, from the 2bpp ones
            opaque, source, words = data
            copies += struct.pack("<B3H", opaque, source, at, words)
            continue
        # a block may be cut at a tile, where a gap ends
        while data:
            most = max(s[1] - s[0] for s in room.free) & ~31
            part, data = data[:most], data[most:]
            copies += struct.pack("<B3H", *room.put(part), at, len(part) // 2)
            at += len(part)
    maps = b""
    for at, old, new in scene["maps"]:
        half = old.size * 2
        bank, start = room.put(old.astype("<u2").tobytes() + new.astype("<u2").tobytes())
        rows, cols = old.shape
        maps += struct.pack("<BH2B2H", bank, at, cols, rows, start + half, half)
    rows = b"".join(
        struct.pack(f"<2B{len(entries)}H", row, len(entries), *entries) for row, entries in scene["rows"].items()
    )
    ramps = b"".join(struct.pack("<16H", *r) for r in scene["ramps"])
    lists = copies + maps + rows
    total = 8 + len(lists) + len(ramps)
    # the ramps are addressed within the bank, so place the record first
    fits = [s for s in room.free if s[1] - s[0] >= total]
    start = min(fits, key=lambda s: s[1] - s[0])[0] & 65535
    head = struct.pack(
        "<BH3BH", scene["flags"], scene["blocks"], len(scene["parts"]) and len(copies) // 7,
        len(scene["maps"]), len(scene["rows"]), start + 8 + len(lists) & 65535,
    )
    place = room.put(head + lists + ramps)
    if place[1] != start:
        raise ValueError("record moved")
    return place


def pose_sum(tiles: bytes) -> int:
    """As opening.asm: two words of each tile."""
    total = 0
    for at in range(0, len(tiles), 16):
        total = total + struct.unpack_from("<H", tiles, at + 2)[0] & 65535
        total = (total << 1 | total >> 15) & 65535
        total = total + struct.unpack_from("<H", tiles, at + 10)[0] & 65535
        total = (total << 3 | total >> 13) & 65535
    return total


def felicia_poses(rom: bytes, room: Room, poses: list) -> dict:
    """Her poses with the colours of the fights."""
    numbers, data, table = {}, b"", {}
    context = T105_CONTEXTS["FELICIA"]
    for pose in poses:
        raws = [pose[i : i + 16] for i in range(0, len(pose), 16)]
        for raw in raws:
            if raw not in numbers:
                numbers[raw] = len(data)
                data += shown(rom, raw, context) or plain(raw)
        if table.setdefault(pose_sum(pose), raws) != raws:
            raise ValueError("two poses look alike")
    bank, at = room.put(data)
    rows = b"".join(
        struct.pack(f"<{1 + len(raws)}H", total, *[at + numbers[r] for r in raws])
        for total, raws in table.items()
    )
    place = room.put(rows)
    print("FELICIA", len(numbers), "tiles", len(table), "poses")
    return {
        "TILE_BANK": bank, "POSE_BANK": place[0], "POSES": place[1],
        "POSE_COUNT": len(table),
    }  # fmt: skip


def more_pictures(result: bytearray, found: dict) -> None:
    """Ending pictures after those of T112; the table moves to a larger place."""
    spec = load(PICTURE_SPEC)
    if set(spec) != set(found):
        raise ValueError("other pictures than in t113_pictures.txt")
    code = bytes(result[PICTURES : PICTURES + 0x600])
    # mov di,MARKS; mov cx,PICTURES; repne scasw
    at = code.index(bytes.fromhex("f2af")) - 6
    if code[at] != 0xBF or code[at + 3] != 0xB9:
        raise ValueError("unexpected picture code")
    marks_at, count = (struct.unpack_from("<H", code, at + i)[0] for i in (1, 4))
    minus = code.index(b"\x81\xef" + struct.pack("<H", marks_at + 2)) + 2
    plus = code.index(b"\x81\xc3" + struct.pack("<H", marks_at - 10 * count)) + 2
    bank = PICTURES & ~65535
    table = bytes(result[bank + marks_at - 10 * count : bank + marks_at])
    marks = bytes(result[bank + marks_at : bank + marks_at + 2 * count])
    free = [list(s) for s in MORE_SPACE]
    for name, picture in found.items():
        materials, lines = spec[name]
        encoded = encode(
            picture["words"], picture["tiles"], picture["shades"], lines, materials
        )
        data = picture_data(encoded)
        place = next(s for s in free if s[1] - s[0] >= len(data))
        start = place[0]
        if set(result[start : start + len(data)]) != {255}:
            raise ValueError("occupied bank")
        result[start : start + len(data)] = data
        place[0] += len(data)
        table += struct.pack(
            "<5H", source_sum(picture), start & 65535, picture["words"].shape[1],
            0x1886, 0xC0 | start >> 16,
        )  # fmt: skip
        marks += struct.pack("<H", mark(picture))
        print(name, len(data), "bytes", encoded[4], "dots with a near colour")
    count += len(found)
    if len({marks[i : i + 2] for i in range(0, len(marks), 2)}) != count:
        raise ValueError("two pictures look alike")
    start, end = MORE
    if len(table + marks) > end - start or set(result[start:end]) != {255}:
        raise ValueError("no room for the table")
    result[start : start + len(table + marks)] = table + marks
    first, marks_at = start & 65535, (start & 65535) + len(table)
    struct.pack_into("<H", result, PICTURES + at + 1, marks_at)
    struct.pack_into("<H", result, PICTURES + at + 4, count)
    struct.pack_into("<H", result, PICTURES + minus, marks_at + 2)
    struct.pack_into("<H", result, PICTURES + plus, first)


def build(rom: bytes, captures: dict, found: dict) -> bytes:
    if sha256(rom).hexdigest() != T112:
        raise ValueError("expected T112")
    result = bytearray(rom)
    felicia = [int(c, 16) for c in catalogue_palettes("t105")["FELICIA"]]
    scenes, room, table = encode_all(captures, felicia), Room(result), b""
    names = felicia_poses(rom, room, captures["MOON"]["poses"])
    order = sorted(scenes, key=lambda n: -size(scenes[n]))
    for name in order:
        s = scenes[name]
        bank, at = record(room, s)
        table += struct.pack("<4H", *s["hashes"], bank, at)
        tiles = size(s) // 32
        print(name, tiles, "tiles", len(s["rows"]), "rows", len(s["ramps"]),
              "ramps", s["wrong"], "dots with a near colour")
    if len({table[i : i + 4] for i in range(0, len(table), 8)}) != len(scenes):
        raise ValueError("two scenes look alike")
    end = PICTURES
    old = bytes(result[end : end + 0x600])
    site = old.index(bytes.fromhex("80 3e a2 d0 01")) + 7  # cmp phase,1; je; call
    if old[site] != 0xE8:
        raise ValueError("unexpected picture code")
    find = end + site + 3 + struct.unpack_from("<H", old, site + 1)[0] & 65535
    convert = old.index(bytes.fromhex("e8"), site + 3)
    while old[convert + 3 : convert + 7] != bytes.fromhex("58e6c2cb"):  # .done
        convert = old.index(bytes.fromhex("e8"), convert + 1)
    text = old.index(bytes.fromhex("a0 11 1b 24 1e"))  # mov al,[TEXT_FRAME]
    target = end + convert + 3 + struct.unpack_from("<H", old, convert + 1)[0]
    start, room_end = BLANK
    blank = assemble("blank_screen", {
        "AT": start & 65535, "ROOM": room_end - start, "BATCHES": BATCHES, "TURN": TURN,
        "DEMO_ON": DEMO_ON, "BASES": BASES, "RANKING": RANKING_BASE,
        "SCENE": SCENE, "QUIET": QUIET,
        **{f"BASE{i}": g[0] for i, g in enumerate(GROUPS)},
        **{f"KIND{i}": g[1] for i, g in enumerate(GROUPS)},
        "CONVERT": target & 65535,
    })[0]  # fmt: skip
    if set(result[start:room_end]) != {255}:
        raise ValueError("occupied bank")
    result[start : start + len(blank)] = blank
    struct.pack_into("<BH", result, end + text, 0xE8, start + 3 - (end + text + 3) & 65535)
    struct.pack_into("<H", result, end + convert + 1, start - (end + convert + 3) & 65535)
    # shown in pictures.asm: the last cell compared, je; jmp forget; call fade; jmp put
    at = old.index(bytes.fromhex("3b853e027403e9")) + 6
    forget = end + at + 3 + struct.unpack_from("<h", old, at + 1)[0]
    at += 3
    if old[at] != 0xE8 or old[at + 3] != 0xE9:
        raise ValueError("unexpected picture code")
    fade = end + at + 3 + struct.unpack_from("<h", old, at + 1)[0]
    start, room_end = LEAVING
    leaving = assemble("picture_end", {
        "AT": start & 65535, "ROOM": room_end - start,
        "FADE": fade & 65535, "FORGET": forget & 65535,
        "SKIP": SKIP, "FRAME": FRAME,
    })[0]  # fmt: skip
    if set(result[start:room_end]) != {255}:
        raise ValueError("occupied bank")
    result[start : start + len(leaving)] = leaving
    struct.pack_into("<h", result, end + at + 1, start - (end + at + 3))
    if result[forget : forget + 5] != bytes.fromhex("c606a2d000"):
        raise ValueError("unexpected picture code")
    result[forget : forget + 5] = struct.pack("<BhH", 0xE8, start + 2 - forget - 3, 0x9090)
    # .outside: in al,C2; push ax; cmp byte [PHASE],2
    at = PICTURES + old.index(bytes.fromhex("e4c250803ea2d002")) + 3
    start, room_end = SIDES
    sides = assemble("picture_sides", {"AT": start & 65535, "ROOM": room_end - start})[0]
    if set(result[start:room_end]) != {255}:
        raise ValueError("occupied bank")
    result[start : start + len(sides)] = sides
    result[at : at + 5] = struct.pack("<BhH", 0xE8, start - at - 3, 0x9090)
    start, end = CODE
    defines = {
        "AT": start & 65535, "ROOM": end - start - len(table), "FIND": find,
        "SCENES": len(scenes), "SKIP": SKIP, "QUIET": QUIET, "PROBE1": PROBES[0],
        "PROBE2": PROBES[1], "FELICIA": T105_CONTEXTS["FELICIA"],
        "FELICIA_TILES": FELICIA_TILES, **names,
    }  # fmt: skip
    length = len(assemble("opening", {**defines, "TABLE": 0xF000})[0])
    code = assemble("opening", {**defines, "TABLE": (start & 65535) + length})[0] + table
    if set(result[start : start + len(code)]) != {255}:
        raise ValueError("occupied bank")
    result[start : start + len(code)] = code
    struct.pack_into("<H", result, PICTURES + site + 1, start - (PICTURES + site + 3) & 65535)
    skip = assemble("opening_skip", {"AT": STUB, "SKIP": SKIP})[0]
    old, new = (
        assemble("menu_tiles", {"MAP_FLAG": 1, **d})[0] for d in ({}, {"QUIET": QUIET})
    )
    # portraits.asm: the places of the groups from RAM (cs: -> ds:)
    for old_code, place in (
        ("2e2bbc0008", BASES), ("2e8b9d0008", BASES),
        ("2e8bbc0008", BASES), ("2e03840008", BASES),
        ("2ef684080802", BASES + 8),  # and whether they are mirrored
    ):  # fmt: skip
        code_bytes = bytes.fromhex(old_code)
        if result.count(code_bytes, 0x090000, 0x090751) != 1:
            raise ValueError("unexpected portrait code")
        at = result.index(code_bytes, 0x090000)
        result[at] = 0x3E
        struct.pack_into("<H", result, at + 3, place)
    choice = bytes.fromhex("09f67503a01582")
    at = result.index(choice, 0x090000, 0x090751)
    result[at : at + 7] = struct.pack("<BH", 0xE8, RANKING - at - 3) + b"\x90" * 4
    first = bytes.fromhex("be0300e8")  # mov si,3; call shown
    if result.count(first, 0x090000, 0x090751) != 2:  # call owner, call shown
        raise ValueError("unexpected portrait code")
    at = result.rindex(first, 0x090000, 0x090751) + 3
    shown_at = at + 3 + struct.unpack_from("<h", result, at + 1)[0]
    struct.pack_into("<h", result, at + 1, RANKING + 2 - at - 3)
    # in the resync: mov al,[si+PORTRAIT_OWN]; or al,al; jz; call find_tile
    look = bytes.fromhex("8a84108208c07415e8")
    if result.count(look, 0x090000, 0x090751) != 1:
        raise ValueError("unexpected portrait code")
    look_at = result.index(look, 0x090000) + 8
    find_tile = look_at + 3 + struct.unpack_from("<h", result, look_at + 1)[0]
    code_bytes = assemble("ranking", {
        "AT": RANKING & 65535, "BASES": BASES, "RANKING": RANKING_BASE,
        "SHOWN": shown_at & 65535, "FIND_TILE": find_tile & 65535,
    })[0]  # fmt: skip
    if set(result[RANKING : RANKING + len(code_bytes)]) != {255}:
        raise ValueError("occupied bank")
    result[RANKING : RANKING + len(code_bytes)] = code_bytes
    entry = RANKING + code_bytes.index(bytes.fromhex("09d275"))
    struct.pack_into("<h", result, look_at + 1, entry - look_at - 3)
    start, end = DEMO
    at, (first, second) = start & 65535, DEMO_GAPS
    demo = assemble("demo_names", {"AT": at, "ROOM": end - start, "DEMO_ON": DEMO_ON})[0]
    if set(result[start:end]) != {255}:
        raise ValueError("occupied bank")
    result[start : start + len(demo)] = demo
    gaps = {
        first: assemble("demo_names", {"FIRST": first, "SECOND": second})[0],
        second: assemble("demo_names", {"LAST": second, "AT": at})[0],
    }
    first, second, last = ROW_GAPS
    gaps[first] = assemble("neutral_row", {"FIRST": first, "SECOND": second})[0]
    gaps[second] = assemble("neutral_row", {"SECOND": second, "LAST": last})[0]
    gaps[last] = assemble("neutral_row", {"LAST": last, "NEUTRAL": NEUTRAL})[0]
    gaps[NEUTRAL] = assemble("neutral_row")[0]
    batch = assemble("blank_resync", {"AT": BATCH, "BATCHES": BATCHES})[0]
    old_turn = bytes.fromhex("f606008201750483eb20cb")  # portraits.asm
    if result.count(old_turn, 0x090000, 0x0A0000) != 1:
        raise ValueError("unexpected portrait code")
    struct.pack_into("<H", result, result.index(old_turn, 0x090000) + 2, TURN)
    for k in HOOK_BANKS:
        base = k << 16
        if set(result[base + BATCH : base + BATCH + 14]) != {255}:
            raise ValueError("unexpected hook")
        result[base + BATCH : base + BATCH + len(batch)] = batch
        for at, part in gaps.items():
            if set(result[base + at : base + at + len(part)]) != {255}:
                raise ValueError("unexpected hook")
            result[base + at : base + at + len(part)] = part
        at = base + ROW
        if result[at : at + 4] != bytes.fromhex("030e68fd"):
            raise ValueError("unexpected hook")
        result[at : at + 4] = struct.pack("<BhB", 0xE8, ROW_GAPS[0] - ROW - 3, 0x90)
        at = base + DEMO_CALL
        if result[at : at + 6] != bytes.fromhex("c70668fd000c"):
            raise ValueError("unexpected portrait stub")
        result[at : at + 6] = struct.pack("<BH", 0xE8, DEMO_GAPS[0] - DEMO_CALL - 3) + b"\x90" * 3
        for end in BATCH_ENDS:
            at = base + end
            if result[at : at + 5] != bytes.fromhex("891e0282c3"):
                raise ValueError("unexpected resync code")
            result[at : at + 3] = struct.pack("<BH", 0xE9, BATCH - end - 3)
        at = base + RESYNC
        if result[at : at + 0x30] != old.ljust(0x30, b"\xff"):
            raise ValueError("unexpected resync code")
        result[at : at + len(new)] = new
        if (
            set(result[base + STUB : base + STUB + STUB_ROOM]) != {255}
            or result[base + ROWS : base + ROWS + 3] != b"\x90" * 3
        ):
            raise ValueError("unexpected hook")
        result[base + STUB : base + STUB + len(skip)] = skip
        result[base + ROWS : base + ROWS + 3] = struct.pack(
            "<BH", 0xE8, STUB - ROWS - 3
        )
    more_pictures(result, found)
    struct.pack_into("<H", result, len(result) - 2, sum(result[:-2]) & 65535)
    digest = sha256(result).hexdigest()
    print(len(code), "bytes of code;", sum(b - a for a, b in room.free), "bytes left")
    print(digest, "matches T113" if digest == T113 else "differs from T113")
    return bytes(result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("t112", type=Path)
    p.add_argument("captures", type=Path)
    p.add_argument("pictures", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    captures = pickle.loads(a.captures.read_bytes())
    found = pickle.loads(a.pictures.read_bytes())
    a.output.write_bytes(build(a.t112.read_bytes(), captures, found))
