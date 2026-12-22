"""Cold replay T100 paths. Keep capture output outside git."""

from contextlib import ExitStack
import ctypes as c
import os, sys, csv, json, hashlib, struct
from pathlib import Path
import numpy as np
from PIL import Image
from check_stage_frame import field

ANCHORS = dict(
    zip(
        "RYU GOUKI KEN DAN SAKURA CHUN-LI MORRIGAN LEI-LEI TABASA FELICIA ZANGIEF IBUKI".split(),
        [598, 636, 537, 508, 541, 522, 543, 524, 529, 602, 535, 540],
    )
)
ROUTES = ["", "l", "r", "rr", "d", "dl", "dr", "drr", "dd", "ddl", "ddr", "ddrr"]


def catalogue_palettes(name: str = "roster") -> dict[str, list[str]]:
    """Fighter palettes identify actors in RAM; T105 uses its own catalogue."""
    path = Path(__file__).resolve().parents[1] / "data/palettes" / (name + ".json")
    fighters = json.loads(path.read_text())["fighters"]
    return {k: v["palette"] if isinstance(v, dict) else v for k, v in fighters.items()}


def replay(
    lib,
    rom: Path,
    out: Path,
    save: bool,
    opponent: bool = False,
    actions: bool = False,
    dense: bool = False,
    half: int | None = None,
    contact: bool = False,
    both: bool = False,
    palettes: str = "roster",
) -> None:
    if not lib.boot(os.fsencode(rom)):
        raise ValueError("ROM load failed")
    lib.retro_get_memory_data.restype = c.c_void_p
    lib.retro_serialize_size.restype = c.c_size_t

    def ram():
        return c.string_at(lib.retro_get_memory_data(2), 65536)

    def state():
        s = c.create_string_buffer(lib.retro_serialize_size())
        if not lib.retro_serialize(s, len(s)):
            raise ValueError("snapshot failed")
        return s.raw

    def load(s):
        if not lib.retro_unserialize(s, len(s)):
            raise ValueError("restore failed")

    def step(n, b=""):
        lib.step(n, sum(1 << "by-sudlra".index(x) for x in b))

    def tap(b, n=15):
        step(4, b)
        step(n)

    pal = catalogue_palettes(palettes)
    step(400)
    tap("s", 150)
    tap("s", 120)
    tap("a", 90)
    tap("a", 120)
    select = state()
    for idx, (name, route) in enumerate(zip(ANCHORS, ROUTES)):
        if half is not None and idx % 2 != half:
            continue
        load(select)
        for b in route:
            tap(b)
        tap("a", 150)
        expected = struct.pack("<16H", *[int(v, 16) for v in pal[name]])
        for j in range(60):
            if ram()[0xFF80:0xFFA0] == expected:
                break
            tap("a", 46)
        else:
            raise ValueError(name)
        if opponent or both:
            other = ram()[0xFFA0:0xFFC0]
            actor = next(
                (
                    k
                    for k, v in pal.items()
                    if struct.pack("<16H", *[int(c, 16) for c in v]) == other
                ),
                None,
            )
            if not actor:
                raise ValueError(f"unidentified opponent {name}")
        anchor = ANCHORS[name]
        print(name, j, flush=True)
        with ExitStack() as streams:
            outputs = []
            for cpu in ((False, True) if both else (opponent,)):
                dest = out / ("opponent" if cpu else "player") if both else out
                folder = dest / (name + "__" + actor if cpu else name)
                folder.mkdir(parents=True, exist_ok=True)
                w = csv.writer(
                    streams.enter_context((folder / "samples.csv").open("w"))
                )
                w.writerow("mode frame visible extra accent colors pose".split())
                outputs.append((cpu, folder, w))

            def record(mode, i):
                r = ram()
                if r[0xFF80:0xFFA0] != expected:
                    raise ValueError(name)
                lcd = np.ctypeslib.as_array(
                    (c.c_uint16 * (224 * 144)).in_dll(lib, "frame")
                ).reshape(144, 224)
                snapshot = state()
                for cpu, folder, w in outputs:
                    result = (
                        measure(snapshot, r, lcd, cpu)
                        if not cpu or r[0xFFA0:0xFFC0] == other
                        else None
                    )
                    if result:
                        counts, tiles = result
                        digest = hashlib.sha256(tiles).hexdigest()
                        if not (folder / (digest + ".bin")).exists():
                            (folder / (digest + ".bin")).write_bytes(tiles)
                        w.writerow([mode, i, *counts, digest])
                        if save:
                            rgb = np.stack(
                                [
                                    ((lcd.astype("u4") >> k) & m) * 255 // m
                                    for k, m in [(11, 31), (5, 63), (0, 31)]
                                ],
                                2,
                            )
                            Image.fromarray(rgb.astype("u1")).save(
                                folder / f"{mode}{i}.png", compress_level=1
                            )
                    else:
                        w.writerow([mode, i, 0, 0, 0, 0, ""])

            if contact:
                from contact_t103 import run_contact

                step(anchor)
                run_contact(step, state, load, record)
                continue
            if actions or dense:
                from actions_t102 import run_inputs

                step(anchor)
                run_inputs(step, state, load, record, dense=dense)
                continue
            z = 0
            for i in range(30, anchor - 120, 5):
                step(i - z)
                z = i
                record("intro", i)
            step(anchor - 120 - z)
            for i in range(120):
                record("idle", i)
                step(1)
            ready = state()
            for mode, key in [
                ("still", ""),
                ("walk", "r"),
                ("back", "l"),
                ("duck", "d"),
                ("jump", "u"),
                ("punch", "a"),
                ("kick", "b"),
                ("low", "da"),
                ("air", "u"),
            ]:
                load(ready)
                for i in range(1, 49):
                    k = key
                    if mode in ["punch", "kick"] and i > 4:
                        k = ""
                    if mode == "low" and i > 4:
                        k = "d"
                    if mode == "air" and i > 7:
                        k = "b" if i <= 12 else ""
                    step(1, k)
                    record(mode, i)
            load(ready)
            step(42, "r")
            close = state()
            for mode, keys in [
                ("closeA", "aaaabbbb"),
                ("closeB", "bbbbaaaa"),
                ("launch", "uuuuuuuuaaaa"),
                ("sweep", "ddddddddddddbbbb"),
                ("dash", "rr..rrrrrrrrrrrrrrrrrrrr"),
            ]:
                load(close)
                for i in range(1, 49):
                    step(1, keys[i - 1].replace(".", "") if i <= len(keys) else "")
                    record(mode, i)
            load(ready)
            step(48)
            for i in range(49, 289):
                step(1)
                record("auto", i)


def measure(s: bytes, r: bytes, lcd: np.ndarray, opponent: bool = False):
    palette = np.frombuffer(r, "<u2", 16, 0xFFA0 if opponent else 0xFF80).astype(int)
    rgb = (palette[:, None] >> [8, 4, 0] & 15) * 17
    codes = ((rgb[:, 0] >> 3) << 11) | ((rgb[:, 1] >> 2) << 5) | (rgb[:, 2] >> 3)
    sheets = np.frombuffer(r, "u1", 4096, 0x7000).reshape(128, 8, 4)
    a = field(s, "FrameWhichActive")[0]
    for i in [a, 1 - a]:
        n = np.frombuffer(field(s, "SpriteCountCache"), "<u4")[i]
        t = (
            np.frombuffer(field(s, "SpriteTable"), "u1")
            .reshape(2, 128, 4)[i, :n]
            .astype(int)
        )
        t = t[(t[:, 0] >= 128) & ((t[:, 1] & 15) == (11 if opponent else 9))]
        if not len(t):
            continue
        slots, f, y, x = t.T
        pix = np.unpackbits(sheets[slots - 128, :, :, None], axis=3).transpose(
            0, 1, 3, 2
        ) @ [1, 2, 4, 8]
        row, col = np.indices((8, 8))
        yy = y[:, None, None] + np.where(f[:, None, None] & 128, 7 - row, row)
        xx = x[:, None, None] + np.where(f[:, None, None] & 64, 7 - col, col)
        m = (pix != 0) & (yy < 144) & (xx < 224)
        px = pix[m]
        if len(px) < 300 or not np.array_equal(lcd[yy[m], xx[m]], codes[px]):
            continue
        unique = np.unique(palette[px])
        extra = (~np.isin(palette[px], palette[1:4])).sum()
        accent = (~np.isin(palette[px], np.r_[palette[1:4], 0])).sum()
        tiles = b"".join(
            struct.pack(
                "<BBB16s32s",
                int(x1 - x.min()),
                int(y1 - y.min()),
                int(flag >> 6),
                r[0x3800 + 16 * k : 0x3810 + 16 * k],
                sheets[k].tobytes(),
            )
            for k, flag, y1, x1 in zip(slots - 128, f, y, x)
        )
        return (len(px), extra, accent, len(unique)), tiles
    return None


if __name__ == "__main__":
    replay(
        c.CDLL(sys.argv[1]),
        Path(sys.argv[2]),
        Path(sys.argv[3]),
        "--png" in sys.argv,
        "--opponent" in sys.argv,
        "--actions" in sys.argv,
        "--dense" in sys.argv,
        next(
            (int(v.split("=")[1]) for v in sys.argv if v in ("--half=0", "--half=1")),
            None,
        ),
        "--contact" in sys.argv,
        "--both" in sys.argv,
        "t105" if "--t105" in sys.argv else "roster",
    )
