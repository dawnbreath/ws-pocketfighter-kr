"""Rebuild T87 scenery from a T76–T86 cartridge, original-based IPS/xdelta or review ZIP.

Cloud Shell requires Python 3.11+, numpy, Pillow, xdelta3 and a git checkout
containing the T86 parent. T76 input additionally requires NASM. Pass the original WS dump, one of the above,
the extracted Saturn MODE1/2352 track 01 and a new private output directory.
Omit the base argument to compare maps only, without xdelta3 or a patched ROM.
"""

import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import zipfile

import numpy as np
from PIL import Image

from t87_drive import ORIGINAL, T57_BACKUP
from release import apply_ips, package
from saturn_stages import reference_image, stage_files, stage_actors
from stage_backgrounds import (
    BLOCK, FIRST_TILE, MATERIALS, MAX_STAGE_TILES, PALETTE_BYTES,
    STAGE_BANK, TILE_DATA, compiled_stages, registered_sample, margin_tiles, extra_colours,
)

T86_COMMIT = "644c26b0aa1339d849c0b706222ecffe5e94dec9"
T57_COMMIT = "59fc52a383d9ba8e545cdbe3bdc14cec2539949f"
T57 = "e05845023a43769875dc479021741ab92aca7f3da3e84272c8f434408c911ffe"
T76 = "982154f6267b665396aaadfd584cc8c63bc6f8be1a0e28d2cfbcecb6996fcc30"
T86 = "51caa8e10776ba862c9c19e90bcef3d1ac60d9666515f746830d7d466a397164"
TRACK = "b3d8134cb472326dd125821e3795385fa746db7ef303106e46b2dec1f4642d7b"


def decode_map(
    rom: bytes, address: int, offset: int, *, light: int | None = None
) -> np.ndarray:
    """Read all 36 x 26 cells at the selected or default brightness."""
    words, lut = struct.unpack_from("<HH", rom, address + PALETTE_BYTES)
    if not 0 < words <= MAX_STAGE_TILES * 16 or words % 16:
        raise ValueError("invalid tile length")
    if lut >= PALETTE_BYTES or lut % 128:
        raise ValueError("invalid brightness table")
    if light is not None:
        if not 0 <= light < 16:
            raise ValueError("brightness must be in 0..15")
        lut = light * 128
    palette = np.frombuffer(rom, "<u2", 64, address + lut).reshape(4, 16)
    cells = np.ndarray((26, 36), "<u2", rom, offset, strides=(128, 2))
    stage = (address - (STAGE_BANK << 16)) // BLOCK
    prefix = margin_tiles(rom, stage)
    extra = extra_colours(rom, stage, lut // 128)
    if extra:
        rows = np.frombuffer(extra, "<u2").reshape(4, 11)
        palette = np.vstack((palette, np.pad(rows, ((0, 0), (5, 0)))))
    tile = (cells.astype(int) & 511) - FIRST_TILE + len(prefix) // 32
    if (np.any((cells & 0x2000) == 0) or np.any(((cells >> 9) & 15) >= len(palette))
            or tile.min() < 0 or tile.max() >= words // 16 + len(prefix) // 32):
        raise ValueError("invalid background bank, palette or tile")
    start = address + TILE_DATA
    planes = np.frombuffer(prefix + rom[start:start + words * 2], "u1").reshape(-1, 8, 4)
    y, x = np.ogrid[:208, :288]
    cell = cells[y // 8, x // 8]
    row = np.where(cell & 0x8000, 7 - y % 8, y % 8)
    shift = np.where(cell & 0x4000, x % 8, 7 - x % 8)
    pixels = planes[tile[y // 8, x // 8], row]
    index = sum(((pixels[..., i] >> shift) & 1) << i for i in range(4))
    bank = (cell >> 9) & 15
    if np.any((bank >= 4) & (index < 5)):
        raise ValueError("extended background uses a reserved HUD colour")
    rgb = palette[bank, index]
    return np.stack([((rgb >> i) & 15) * 17 for i in (8, 4, 0)], axis=-1).astype("u1")


def rebuild(original: bytes, base: bytes | None, track: Path, edges: list):
    stages = compiled_stages(original, track, edges)
    if base is None:
        return None, [preview for _, _, _, preview in stages]
    image = bytearray(base)
    previews = []
    offsets = []
    for number, (offset, cells, payload, preview) in enumerate(stages):
        address = (STAGE_BANK << 16) + number * BLOCK
        if len(payload) > BLOCK or cells.shape != (26, 36):
            raise ValueError(f"unexpected stage layout at ST{number:02}")
        image[address : address + BLOCK] = payload.ljust(BLOCK, b"\xff")
        for row, entries in enumerate(cells):
            start = len(base) - len(original) + offset + row * 128
            image[start : start + entries.nbytes] = entries.astype("<u2").tobytes()
        offsets.append(len(base) - len(original) + offset)
        previews.append(preview)
    image[-2:] = (sum(image[:-2]) & 65535).to_bytes(2, "little")
    result = bytes(image)
    for number, (offset, preview) in enumerate(zip(offsets, previews, strict=True)):
        decoded = decode_map(result, (STAGE_BANK << 16) + number * BLOCK, offset)
        if not np.array_equal(decoded, np.asarray(preview)):
            raise ValueError(f"ST{number:02} cartridge readback differs from preview")
    return result, previews


def preview_code(flags):
    """Build only the two stage integration points into the historical T57 code."""
    def historical(ref, filename):
        return subprocess.check_output(
            ["git", "show", f"{ref}:src/{filename}"], cwd=MATERIALS.parent, text=True
        )

    old = historical(T57_COMMIT, "col.asm")
    _, scan, light = historical(T86_COMMIT, "col.asm").split("%ifdef STAGE_BG\n")
    begin = "scanmap:\n    mov cx,1024\n.s: lodsw\n"
    end = "    loop .s\n    ret"
    head, body = old.split(begin)
    tail = body[body.index(end):]
    hooked = head + begin + scan.split("%else\n")[0] + tail
    entry = "fighter_palettes:\n"
    head, tail = hooked.split(entry)
    hooked = head + entry + light.split("%endif\n")[0] + tail
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "colour_layout.inc").write_text(historical(T57_COMMIT, "colour_layout.inc"))
        def assemble(text):
            (root / "col.asm").write_text(text)
            subprocess.run(["nasm", "-f", "bin", *("-D" + k + "=1" for k in flags),
                            "col.asm", "-o", "col.bin"], cwd=root, check=True)
            return (root / "col.bin").read_bytes()
        return assemble(old), assemble(hooked)


def prepare_layout(original: bytes, source: bytes) -> bytes:
    """Upgrade the exact pre-background build without regenerating fighter shards."""
    digest = hashlib.sha256(source).hexdigest()
    if digest not in (T57, T76):
        return source
    import asm
    from build import COL_IDX, Rom, far
    from colour_layout import CLASS_SHARD_BANK_BASE, CLASS_SHARD_COUNT
    from stage_backgrounds import install_stage_hooks

    rom = Rom(original, source)
    flags = dict.fromkeys(("PREFIX_INDEX", "CONTEXT", "SHARDED", "FULLTILE",
                           "BPP4", "HYBRID", "CTAB", "FPAL"), "1")
    if digest == T57:
        del flags["PREFIX_INDEX"]
        plain, colour = preview_code(flags)
    else:
        plain, _ = asm.assemble("col", flags)
        colour, _ = asm.assemble("col", dict(flags, STAGE_BG="1"))
    # Scene lookup starts at +0800. The code is replicated in all colour banks.
    if max(len(plain), len(colour)) >= 0x800:
        raise ValueError("colour code overlaps scene lookup")
    first = CLASS_SHARD_BANK_BASE - 0xC0
    for bank in (COL_IDX, *range(first, first + CLASS_SHARD_COUNT)):
        address = bank << 16
        if source[address:address + 0x800] != plain.ljust(0x800, b"\xff"):
            raise ValueError(f"unexpected pre-stage colour routine in bank {bank:02x}")
        rom.b[address:address + 0x800] = colour.ljust(0x800, b"\xff")
    start = STAGE_BANK << 16
    if source[start:start + BLOCK * 8] != b"\xff" * (BLOCK * 8):
        raise ValueError("occupied pre-stage banks")
    install_stage_hooks(rom, asm.assemble, far)
    return rom.finish()


def recover_t57(archive, original):
    """Select by reconstructed digest, never by ZIP order or old working names."""
    members = archive.infolist()
    formats = (".ips", ".ws", ".xdelta", ".xdelta3")
    patches = [p for p in members if p.filename.lower().endswith(formats)]
    saves = sum(p.filename.lower().endswith((".mcs", ".sav", ".eep")) for p in members)
    print(f"T57 ZIP: {len(patches)} patch/cartridge entries, {saves} save/state entries")
    for item in sorted(patches, key=lambda p: formats.index(Path(p.filename).suffix.lower())):
        try:
            result = decode_base(Path(item.filename).suffix.lower(), archive.read(item), original)
        except (ValueError, subprocess.CalledProcessError):
            continue
        if hashlib.sha256(result).hexdigest() == T57:
            print("T57 SHA-256 verified")
            return result
    raise ValueError("no patch in the backup reproduced the T57 cartridge")


def read_base(path: Path, original: bytes) -> bytes:
    """Accept a real cartridge or one unambiguous original-based patch."""
    suffix = path.suffix.lower()
    if suffix == ".zip":
        with path.open("rb") as stream:
            known_backup = hashlib.file_digest(stream, "sha256").hexdigest() == T57_BACKUP
        with zipfile.ZipFile(path) as archive:
            if known_backup:
                return recover_t57(archive, original)
            patches = [p for p in archive.infolist()
                       if p.filename.lower().endswith((".ips", ".xdelta", ".xdelta3"))]
            named = [p for p in patches if "original" in Path(p.filename).name.lower()
                     or "from-original" in Path(p.filename.lower()).parts]
            choices = named or patches
            if len(choices) > 1 and named:
                # A release includes both formats of the same patch.
                stems = {Path(p.filename).with_suffix("") for p in named}
                if len(stems) == 1:
                    choices = [p for p in named if p.filename.lower().endswith(".ips")]
            if len(choices) != 1:
                raise ValueError("supply the original-based patch separately")
            suffix = Path(choices[0].filename).suffix.lower()
            data = archive.read(choices[0])
    else:
        data = path.read_bytes()
    return decode_base(suffix, data, original)


def decode_base(suffix, data, original):
    if suffix == ".ws":
        base = data
    elif suffix == ".ips":
        base = apply_ips(original, data)
    elif suffix in (".xdelta", ".xdelta3"):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "original.bin").write_bytes(original)
            (root / "patch.xdelta").write_bytes(data)
            subprocess.run(["xdelta3", "-d", "-D", "-R", "-s", "original.bin",
                            "patch.xdelta", "patched.bin"], cwd=root, check=True)
            base = (root / "patched.bin").read_bytes()
    else:
        raise ValueError("expected WS, IPS, xdelta or a review ZIP")
    if len(base) != 2 * len(original):
        raise ValueError("expected a 4 MiB colour cartridge")
    return base


def compare_detail(reference, region, left, right, protected, frames=None):
    """Compare T86/T87 with the same raw Saturn crop, before WS relief blending."""
    x, y, end_x, end_y = region["ws"]
    sample = registered_sample(reference, frames or {}, region, *left.size)
    valid = np.asarray(sample)[..., 3] > 0
    for other in protected:
        if (not region.get("refit_background") and
                other.get("name") in (*region.get("occludes", ()), *region.get("refit_over", ()))):
            continue
        a, b, c, d = other["ws"]
        if a < end_x and b < end_y and c > x and d > y:
            valid[max(b - y, 0):d - y, max(a - x, 0):c - x] = False
    before, after = (im.crop(region["ws"]) for im in (left, right))
    goal = np.asarray(sample, dtype=np.int16)[..., :3]
    prior, current = (np.abs(np.asarray(im) - goal).sum(axis=2) for im in (before, after))
    eligible = int(valid.sum())
    errors = [int(diff[valid].sum()) / (3 * eligible) if eligible else None
              for diff in (prior, current)]
    if region.get("refit_rgb") or region.get("refit_background"):
        changed = (np.asarray(before) != np.asarray(after)).any(axis=2)
        # Earlier foreground passes own overlapping parts of a backdrop.
        if region.get("refit_background"):
            changed &= valid
        if (changed & (~valid | (current >= prior))).any():
            raise ValueError(f"non-improving colour change in {region['name']}")
    strip = Image.new("RGB", (3 * sample.width, sample.height))
    for i, crop in enumerate((sample, before, after)):
        strip.paste(crop, (i * sample.width, 0))
    report = dict(eligible=eligible, t86_mae=errors[0], t87_mae=errors[1],
                  improved=int(((current < prior) & valid).sum()),
                  worse=int(((current > prior) & valid).sum()))
    return valid, report, strip


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("base", nargs="?", type=Path, help="omit for map comparison only")
    parser.add_argument("track", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--lcd-probe", type=Path, help="built Beetle display checker")
    parser.add_argument("--expect-base", choices=("t57", "t87"))
    args = parser.parse_args()
    if args.out.exists():
        parser.error("choose a new output directory")
    original = args.original.read_bytes()
    if hashlib.sha256(original).hexdigest() != ORIGINAL:
        parser.error("incorrect Japanese WonderSwan dump")
    source = read_base(args.base, original) if args.base is not None else None
    preview = source is not None and hashlib.sha256(source).hexdigest() == T57
    if args.expect_base and (source is None or preview != (args.expect_base == "t57")):
        parser.error("selected mode and base do not match")
    with args.track.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != TRACK:
            parser.error("incorrect Saturn data track")

    path = MATERIALS.with_name("scenery-edges.json")
    old = json.loads(subprocess.check_output(
        ["git", "show", f"{T86_COMMIT}:data/stages/scenery-edges.json"], cwd=path.parent
    ))
    # Without a private base, only populate the in-memory map and tile layout.
    # The display program reads these buffers without booting or exporting them.
    layout = prepare_layout(original, source) if source is not None else None
    if source is None and args.lcd_probe:
        layout = bytes(len(original)) + original
    base, before = rebuild(original, layout, args.track, old)
    if source is not None and not preview and hashlib.sha256(base).hexdigest() != T86:
        raise ValueError("could not reproduce T86 from this input and Saturn track")
    edges = json.loads(path.read_text())
    target, after = rebuild(original, base, args.track, edges)
    changes = {}
    metrics = {}
    sources = stage_files(args.track)
    layers = [
        json.loads(MATERIALS.with_name(name + ".json").read_text())
        for name in ("details", "spectators", "scenery-insets")
    ]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as temp:
        folder = Path(temp) / "candidate"
        folder.mkdir()
        for number, (left, right) in enumerate(zip(before, after, strict=True)):
            reference = reference_image(sources[number], number)
            reference.save(folder / f"ST{number:02}-Saturn.png")
            fixed = [item for group in layers for item in group[number]]
            delta = (np.asarray(left) != np.asarray(right)).any(axis=2)
            allowed = np.zeros(delta.shape, dtype=bool)
            updates = [r for r in edges[number] if r not in old[number]]
            ids = {r["frame"] for r in updates if "frame" in r}
            frames = stage_actors(sources[number], ids) if ids else {}
            for region in updates:
                x, y, end_x, end_y = region["ws"]
                # Final refinements respect adjacent registrations even when
                # their layer was fitted later than the original detail.
                earlier = [r for r in edges[number] if r is not region and
                           (region.get("refit_rgb") or region.get("refit_background")
                            or r.get("layer", 0) < region.get("layer", 0))]
                valid, report, strip = compare_detail(
                    reference, region, left, right, fixed + earlier, frames
                )
                if (allowed[y:end_y, x:end_x] & valid).any():
                    raise ValueError(f"duplicate comparison pixel in {region['name']}")
                allowed[y:end_y, x:end_x] |= valid
                filename = f"ST{number:02}-crop-{len(metrics):02}.png"
                strip.save(folder / filename)
                metrics[region["name"]] = dict(report, image=filename)
                changes[region["name"]] = int((delta[y:end_y, x:end_x] & valid).sum())
            if (delta & ~allowed).any():
                raise ValueError(f"unexpected map changes on ST{number:02}")
            pair = Image.new("RGB", (576, 208))
            pair.paste(left)
            pair.paste(right, (288, 0))
            pair.save(folder / f"ST{number:02}-T86-T87.png")
        (folder / "saturn-errors.json").write_text(json.dumps(metrics, indent=2) + "\n")
        (folder / "changed-pixels.json").write_text(json.dumps(changes, indent=2) + "\n")
        if args.lcd_probe:
            from stage_lcd import compare_boot, verify
            probe = args.lcd_probe.resolve()
            verify(probe, folder, target, base)
            if source is not None:
                compare_boot(probe, source if preview else base, target, folder)
        if source is not None:
            previous = Path(temp) / ("T57.ws" if preview else "T86.ws")
            previous.write_bytes(source if preview else base)
            cartridge = folder / ("T57-stage-preview.ws" if preview else "T87.ws")
            cartridge.write_bytes(target)
            dest = folder / "T57-stage-preview" if preview else folder
            if preview:
                dest.mkdir()
                (dest / "PREVIEW.txt").write_text(
                    "T57 Korean build with T87 scenery only. T58-T76 fighter updates are absent.\n"
                    "Use a new save directory. Existing states are untested.\n")
            package(previous, cartridge, dest / ("from-T57" if preview else "from-T86"), "xdelta3")
            package(args.original, cartridge, dest / "from-original", "xdelta3")
        folder.rename(args.out)
    if source is None:
        print("Map comparison only", args.out)
        return
    print("T57 scenery preview" if preview else "T87 candidate", hashlib.sha256(target).hexdigest())
    print("Mednafen LCD and save-state checks pending")


if __name__ == "__main__":
    main()
