"""Rebuild T87 scenery from a T77–T86 cartridge, original-based IPS or review ZIP.

Cloud Shell requires Python 3.11+, numpy, Pillow, xdelta3 and a git checkout
containing the T86 parent. Pass the original WS dump, one of the above,
the extracted Saturn MODE1/2352 track 01 and a new private output directory.
Omit the base argument to compare maps only, without xdelta3 or a patched ROM.
"""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import zipfile

import numpy as np
from PIL import Image

from release import apply_ips, package
from stage_backgrounds import BLOCK, MATERIALS, STAGE_BANK, compiled_stages

T86_COMMIT = "644c26b0aa1339d849c0b706222ecffe5e94dec9"
ORIGINAL = "b47c8692ed9ab0c1ee598ae32126d30daef7f8bc8948c33d6919dd4c7505905e"
T86 = "51caa8e10776ba862c9c19e90bcef3d1ac60d9666515f746830d7d466a397164"
TRACK = "b3d8134cb472326dd125821e3795385fa746db7ef303106e46b2dec1f4642d7b"


def rebuild(original: bytes, base: bytes | None, track: Path, edges: list):
    stages = compiled_stages(original, track, edges)
    if base is None:
        return None, [preview for _, _, _, preview in stages]
    image = bytearray(base)
    previews = []
    for number, (offset, cells, payload, preview) in enumerate(stages):
        address = (STAGE_BANK << 16) + number * BLOCK
        if len(payload) > BLOCK or cells.shape != (26, 36):
            raise ValueError(f"unexpected stage layout at ST{number:02}")
        image[address : address + BLOCK] = payload.ljust(BLOCK, b"\xff")
        for row, entries in enumerate(cells):
            start = len(base) - len(original) + offset + row * 128
            image[start : start + entries.nbytes] = entries.astype("<u2").tobytes()
        previews.append(preview)
    image[-2:] = (sum(image[:-2]) & 65535).to_bytes(2, "little")
    return bytes(image), previews


def read_base(path: Path, original: bytes) -> bytes:
    """Read a private source. The reconstructed T86 digest verifies compatibility."""
    if path.suffix.lower() == ".ws":
        base = path.read_bytes()
    elif path.suffix.lower() == ".ips":
        base = apply_ips(original, path.read_bytes())
    else:
        with zipfile.ZipFile(path) as archive:
            patches = [
                item for item in archive.infolist()
                if item.filename.lower().endswith(".ips")
            ]
            if len(patches) > 1:
                patches = [
                    item for item in patches if "original" in Path(item.filename).name.lower()
                ]
            if len(patches) != 1:
                raise ValueError("supply the original-based IPS separately")
            base = apply_ips(original, archive.read(patches[0]))
    if len(base) != 2 * len(original):
        raise ValueError("expected a 4 MiB colour cartridge")
    return base


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("base", nargs="?", type=Path, help="omit for map comparison only")
    parser.add_argument("track", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("choose a new output directory")
    original = args.original.read_bytes()
    if hashlib.sha256(original).hexdigest() != ORIGINAL:
        parser.error("incorrect Japanese WonderSwan dump")
    source = read_base(args.base, original) if args.base is not None else None
    with args.track.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != TRACK:
            parser.error("incorrect Saturn data track")

    path = MATERIALS.with_name("scenery-edges.json")
    old = json.loads(subprocess.check_output(
        ["git", "show", f"{T86_COMMIT}:data/stages/scenery-edges.json"], cwd=path.parent
    ))
    base, before = rebuild(original, source, args.track, old)
    if base is not None and hashlib.sha256(base).hexdigest() != T86:
        raise ValueError("could not reproduce T86 from this input and Saturn track")
    edges = json.loads(path.read_text())
    target, after = rebuild(original, base, args.track, edges)
    changes = {}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as temp:
        folder = Path(temp) / "candidate"
        folder.mkdir()
        for number, (left, right) in enumerate(zip(before, after, strict=True)):
            delta = (np.asarray(left) != np.asarray(right)).any(axis=2)
            allowed = np.zeros(delta.shape, dtype=bool)
            for region in edges[number]:
                if region in old[number]:
                    continue
                x, y, end_x, end_y = region["ws"]
                allowed[y:end_y, x:end_x] = True
                changes[region["name"]] = int(delta[y:end_y, x:end_x].sum())
            if (delta & ~allowed).any():
                raise ValueError(f"unexpected map changes on ST{number:02}")
            pair = Image.new("RGB", (576, 208))
            pair.paste(left)
            pair.paste(right, (288, 0))
            pair.save(folder / f"ST{number:02}-T86-T87.png")
        (folder / "changed-pixels.json").write_text(json.dumps(changes, indent=2) + "\n")
        if base is not None:
            previous = Path(temp) / "T86.ws"
            previous.write_bytes(base)
            cartridge = folder / "T87.ws"
            cartridge.write_bytes(target)
            package(previous, cartridge, folder / "from-T86", "xdelta3")
            package(args.original, cartridge, folder / "from-original", "xdelta3")
        folder.rename(args.out)
    if target is None:
        print("Map comparison only", args.out)
        return
    print("T87 candidate", hashlib.sha256(target).hexdigest())
    print("Mednafen LCD and save-state checks pending")


if __name__ == "__main__":
    main()
