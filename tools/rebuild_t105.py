"""Replace T104 fighter colours with the pose-labelled T105 catalogue.

Data only: sprite tables, palettes and the unused HUD selector byte change.
Tiles also used by menus, cards or another fighter keep their T104 fallback row;
each fighter then selects its own row. The remaining space gives card duels
team-ramp-safe fallback rows. No code, text, stage or 2bpp graphic changes.
"""

import argparse
from bisect import bisect
from collections import Counter
from hashlib import sha256
from pathlib import Path
import struct

import numpy as np

from check_t101 import catalogue
from class_table import CONTEXT_RECORD, HEADER, hash16, validate_table
from fighter_contexts import T105_CONTEXTS
from fighter_palettes import POINTER_OFFSET, ROW_BASE, ROW_SIZE
from capture_t101 import catalogue_palettes
from pose_colours import pack, planes, read, specs
from rebuild_t104 import PALETTE, PREFIX, TABLE
from sharded_colour_table import context_prefix_index

T104 = "318de451496db39b69815da0f21c7903dacec6373c445b7c397da7293377ea81"
ORDER = (
    "RYU KEN CHUN-LI SAKURA MORRIGAN LEI-LEI FELICIA TABASA IBUKI ZANGIEF DAN GOUKI"
).split()
SELECTOR = 21
FIGHTER_GRAPHICS = 0x200000
CAPACITY = (65536 - TABLE - HEADER.size - 64) // CONTEXT_RECORD.size


def plain(raw: bytes) -> bytes:
    """What the copier draws for a tile without a row."""
    return b"".join(raw[i : i + 2] + bytes(2) for i in range(0, 16, 2))


def ramp_safe(raw: bytes, out: bytes) -> bytes:
    """Same colour group, with index % 4 equal to the source shade."""
    t, q = planes(raw), planes(out)
    return pack(np.where(t > 0, q // 4 * 4 + t, 0).astype("u1"))


def recolour(raw: bytes, out: bytes, spec: dict) -> bytes:
    """Carry a T104 row that no capture shows over to the new palette."""
    t, q = planes(raw), planes(out)
    result = np.zeros((8, 8), "u1")
    for y, x in zip(*np.nonzero(t)):
        name = spec["t104"][q[y, x]]
        shades = spec["materials"].get(name, spec["materials"]["S"])
        result[y, x] = shades[t[y, x] - 1]
    return pack(result)


def positions(rom: bytes, tiles: set[bytes]) -> dict[bytes, list[int]]:
    """Find source tiles anywhere outside the colour banks."""
    data = np.frombuffer(rom, "u1")
    pairs = np.lib.stride_tricks.sliding_window_view(data, 16).copy().view("<u8")
    mix = np.uint64(1000003)
    key = np.array([np.frombuffer(t, "<u8") for t in tiles])
    known = np.sort(key[:, 0] * mix + key[:, 1])
    probe = pairs[:, 0] * mix + pairs[:, 1]
    at = np.searchsorted(known, probe)
    at[at == len(known)] = 0
    found = {}
    for p in np.nonzero(known[at] == probe)[0].tolist():
        if 0xD0000 <= p < 0xE0000 or 0x100000 <= p < FIGHTER_GRAPHICS:
            continue
        if (raw := rom[p : p + 16]) in tiles:
            found.setdefault(raw, []).append(p)
    return found


def locate(rom: bytes, colours: dict, old: dict) -> tuple[dict[bytes, str], set[bytes]]:
    """Owner of rows not captured, and tiles also stored outside fighter art."""
    owners = {}
    for actor, tiles in colours.items():
        for raw in tiles:
            owners.setdefault(raw, []).append(actor)
    tiles = set(owners) | {raw for raw, _ in old}
    where = positions(rom, tiles)
    known = sorted(
        (p, actors[0])
        for raw, actors in owners.items()
        if len(actors) == 1
        for p in where.get(raw, [])
        if p >= FIGHTER_GRAPHICS
    )
    offsets = [p for p, _ in known]
    pages = np.bincount(np.array(offsets) >> 12, minlength=len(rom) >> 12)
    dense = np.convolve(pages, np.ones(5, int), "same") >= 25
    shared = {
        raw
        for raw in tiles
        if raw not in where or any(not dense[p >> 12] for p in where[raw])
    }
    guess = {}
    for raw in tiles - set(owners):
        near = Counter()
        for p in where.get(raw, []):
            near.update(
                a
                for _, a in known[bisect(offsets, p - 3000) : bisect(offsets, p + 3000)]
            )
        guess[raw] = min(near, key=lambda a: (-near[a], a)) if near else "RYU"
    return guess, shared


def choose(old: dict, colours: dict, owner: dict, shared: set, team: set) -> dict:
    """Pick rows for every (source, selector) within each shard's capacity."""
    spec = specs()
    actors = {context: actor for actor, context in T105_CONTEXTS.items()}
    owned = {}
    for actor, tiles in colours.items():
        for raw, value in tiles.items():
            owned.setdefault(raw, {})[actor] = value
    rows = {}
    for raw, choices in owned.items():
        if len(choices) > 1 or raw in shared:
            rows[raw, 255] = old.get((raw, 255), plain(raw))
        else:
            rows[raw, 255] = next(iter(choices.values()))[0]
        for actor, (out, _) in choices.items():
            if out != rows[raw, 255]:
                rows[raw, T105_CONTEXTS[actor]] = out
    for (raw, context), out in old.items():
        if raw in owned:
            continue
        if context == 255 and raw in shared:
            rows[raw, context] = out
        else:
            actor = owner[raw] if context == 255 else actors[context]
            rows[raw, context] = recolour(raw, out, spec[actor])
    weight = {raw: sum(n for _, n in v.values()) for raw, v in owned.items()}
    selected = {raw for raw, context in rows if context != 255}
    optional = []
    for raw, context in list(rows):
        if context == 255 and raw not in selected:
            changed = int((planes(rows[raw, 255]) != planes(raw)).sum())
            if changed and raw in shared:
                continue
            if changed:
                optional.append((changed * (weight.get(raw, 0) + 0.5), raw))
            else:
                del rows[raw, 255]
    count = Counter(hash16(raw) >> 12 for raw, _ in rows)
    dropped = 0
    for _, raw in sorted(optional):
        if count[hash16(raw) >> 12] > CAPACITY:
            del rows[raw, 255]
            count[hash16(raw) >> 12] -= 1
            dropped += 1
    if max(count.values()) > CAPACITY:
        raise ValueError("shard overflow")
    extra = [
        (raw not in team, -weight[raw], raw)
        for raw, choices in owned.items()
        if (raw, 255) in rows
        and len(choices) == 1
        and raw not in shared
        and ramp_safe(raw, rows[raw, 255]) != rows[raw, 255]
    ]
    safe = 0
    for _, _, raw in sorted(extra):
        if count[hash16(raw) >> 12] < CAPACITY:
            out = rows[raw, 255]
            rows[raw, 255] = ramp_safe(raw, out)
            rows[raw, T105_CONTEXTS[next(iter(owned[raw]))]] = out
            count[hash16(raw) >> 12] += 1
            safe += 1
    print(len(rows), "rows", dropped, "dropped", safe, "of", len(extra), "ramp-safe")
    return rows


def write_bank(bank: bytes, rows: dict, shard: int) -> bytes:
    out = bytearray(bank)
    before, after = catalogue_palettes(), catalogue_palettes("t105")
    encode = lambda p: struct.pack("<16H", *[int(v, 16) for v in p])
    for i, actor in enumerate(ORDER):
        row = ROW_BASE + ROW_SIZE * i
        pointer = struct.unpack_from("<H", bank, row + POINTER_OFFSET)[0]
        if pointer != PALETTE + 32 * (i + 1):
            raise ValueError("unexpected palette pointer")
        if bank[pointer : pointer + 32] != encode(before[actor]):
            raise ValueError("unexpected T104 palette")
        if bank[row + SELECTOR] not in (0, T105_CONTEXTS[actor]):
            raise ValueError("selector byte in use")
        out[row + SELECTOR] = T105_CONTEXTS[actor]
        out[pointer : pointer + 32] = encode(after[actor])
    count = HEADER.unpack_from(bank, TABLE)[1]
    end = TABLE + HEADER.size + count * CONTEXT_RECORD.size
    records = sorted(
        (hash16(raw), raw, context, 0, tile)
        for (raw, context), tile in rows.items()
        if hash16(raw) >> 12 == shard
    )
    table = HEADER.pack(b"CTB4", len(records))
    table += b"".join(CONTEXT_RECORD.pack(*r) for r in records) + bank[end : end + 64]
    validate_table(table, compact=True)
    out[PREFIX:TABLE] = context_prefix_index(table).ljust(TABLE - PREFIX, b"\xff")
    out[TABLE:] = table.ljust(65536 - TABLE, b"\xff")
    return bytes(out)


def build(rom: bytes, colours: dict, ui: list[Path]) -> bytes:
    if sha256(rom).hexdigest() != T104:
        raise ValueError("expected T104")
    if set(colours) != set(ORDER):
        raise ValueError("expected twelve fighters")
    seen = {"screen": set(), "team": set()}
    for path in ui:
        for line in path.read_text().splitlines():
            kind, raw, _ = line.split(",")
            seen[kind].add(bytes.fromhex(raw))
    if not seen["screen"]:
        raise ValueError("menu and card tiles are required")
    old = catalogue(rom, compact=True)
    owner, shared = locate(rom, colours, old)
    rows = choose(old, colours, owner, shared | seen["screen"], seen["team"])
    result = bytearray(rom)
    for k in (13, *range(16, 32)):
        shard = 0 if k == 13 else k - 16
        a = k << 16
        result[a : a + 65536] = write_bank(rom[a : a + 65536], rows, shard)
    struct.pack_into("<H", result, len(result) - 2, sum(result[:-2]) & 65535)
    data = bytes(result)
    if catalogue(data, compact=True) != rows:
        raise ValueError("catalogue mismatch")
    if data[0xD0000:0xE0000] != data[0x100000:0x110000]:
        raise ValueError("mirror mismatch")
    print(sha256(data).hexdigest())
    return data


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("t104", "colours", "output"):
        p.add_argument(name, type=Path)
    p.add_argument("ui", type=Path, nargs="+", help="ui_tiles_t105.py outputs")
    a = p.parse_args()
    a.output.write_bytes(build(a.t104.read_bytes(), read(a.colours), a.ui))
