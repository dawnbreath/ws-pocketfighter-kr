"""Replay T88–T90 review snapshots on T90 in a fresh Mednafen home."""

import argparse
import csv
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

from PIL import Image

from check_stage_frame import check
from regress import MCP, digest

T90 = "b21d3b9cf826dea1247459cc1d586deb5653f9be6dad544bfae7fed665697d93"
ARCHIVES = {
    90: "5849aab4fd1aed365785c2a509a756633fb3c9e4ab07d472d1a97ddf680b35ce",
    89: "a4929aaf3c892db2f868f624b250d00ef9bbb6a55e246f52a28811a6ab5a7991",
    88: "cb98b90125f3ab2ebdbf45830586368b01d958603e5df2daf14524b5a8795d80",
}


def replay(client: MCP, path: Path, rom: bytes, stage: int) -> dict:
    try:
        client.call("load_state", dict(path=str(path)))
    except RuntimeError as error:
        if "invalid snapshot history record" in str(error):
            return {"status": "history rejected"}
        raise
    results = {"status": "loaded"}
    previous = 0
    for frame in (0, 40):
        if frame:
            client.call("step", dict(count=frame - previous, unit="frames"))
        previous = frame
        image = path.with_suffix(f".{frame}.png")
        state = path.with_suffix(f".{frame}.mcs")
        client.call("screenshot", dict(save_path=str(image)))
        client.call("save_state", dict(path=str(state)))

        with Image.open(image) as lcd:
            if lcd.size != (224, 144):
                raise ValueError("expected native LCD")
            report = check(rom, state.read_bytes(), lcd)
            if report["stage"] != stage:
                raise ValueError("stage mismatch")
            results[f"frame_{frame}"] = sha256(lcd.convert("RGB").tobytes()).hexdigest()
    return results


def audit(rom: Path, reviews: Path, out: Path, binary: Path, mednafen: Path) -> None:
    cartridge = rom.read_bytes()
    if sha256(cartridge).hexdigest() != T90:
        raise ValueError("expected T90 ROM")
    archives = {}
    for version, sha in ARCHIVES.items():
        path = reviews / f"Pocket-Fighter-KR-T{version}-review.zip"
        if digest(path) != sha:
            raise ValueError(f"unexpected T{version} review ZIP")
        archives[version] = path
    out = out.resolve()
    out.mkdir()
    client = MCP(binary, out, mednafen)
    launch = None
    rows = []
    try:
        client.call("bootstrap")
        args = dict(content_path=str(rom.resolve()), system="wswan")
        client.call("launch_plan", args)
        launch = client.call(
            "launch", dict(**args, display=False, sound=False, start_frozen=True)
        )
        client.call("step", dict(count=2, unit="frames"))
        for stage in range(8):
            for scene in ("intro", "fight"):
                name = f"ST{stage:02}-{scene}.mcs"
                for version, archive in archives.items():
                    path = out / f"T{version}-{name}"
                    with ZipFile(archive) as z:
                        path.write_bytes(z.read("states/" + name))
                    result = replay(client, path, cartridge, stage)
                    if version == 90:
                        if result["status"] != "loaded":
                            raise ValueError("native state rejected")
                        with ZipFile(archive) as z, z.open(
                            f"LCD/T90-{name[:-4]}.png"
                        ) as stream:
                            with Image.open(stream) as image:
                                if (
                                    sha256(image.convert("RGB").tobytes()).hexdigest()
                                    != result["frame_0"]
                                ):
                                    raise ValueError(
                                        "native LCD differs from review ZIP"
                                    )
                        if replay(client, path, cartridge, stage) != result:
                            raise ValueError("non-deterministic restoration")
                    rows.append(
                        dict(version=version, name=name, sha256=digest(path), **result)
                    )
    finally:
        try:
            if launch:
                client.call("stop", dict(launch_id=launch["launch_id"]))
        finally:
            client.close()
    with (out / "audit.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("rom", "reviews", "out", "binary", "mednafen"):
        parser.add_argument(arg, type=Path)
    audit(**vars(parser.parse_args()))
