"""Package only known T90 states with a local Korean review index."""

import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from audit_stage_states import ARCHIVES, T90
from regress import digest

STAGES = (
    "바",
    "장난감 가게",
    "스키장",
    "해변",
    "차이나타운",
    "화로 홀",
    "달빛 동굴",
    "저택",
)
SCENES = {"intro": "도입부", "fight": "라운드 시작"}


def package(reviews: Path, report: Path, output: Path) -> None:
    with report.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    lookup = {}
    files = {}
    names = [f"ST{i:02}-{scene}" for i in range(8) for scene in SCENES]
    for version, expected in ARCHIVES.items():
        archive = reviews / f"Pocket-Fighter-KR-T{version}-review.zip"
        if digest(archive) != expected:
            raise ValueError("unexpected review archive")
        with ZipFile(archive) as z:
            for name in names:
                raw = z.read(f"states/{name}.mcs")
                fingerprint = sha256(raw).hexdigest()
                lookup[fingerprint] = [version, name]
                if version == 90:
                    files[f"T90-{name}.mcs"] = raw
                    image = f"LCD/T90-{name}.png"
                    files[image] = z.read(image)
    expected_rows = {
        (
            str(v),
            name + ".mcs",
            fingerprint,
            "loaded" if v == 90 else "history rejected",
        )
        for fingerprint, (v, name) in lookup.items()
    }
    if (
        len(rows) != 48
        or {(row["version"], row["name"], row["sha256"], row["status"]) for row in rows}
        != expected_rows
    ):
        raise ValueError("audit results differ from the expected 48 snapshots")
    cards = []
    for i, stage in enumerate(STAGES):
        for scene, label in SCENES.items():
            key = f"ST{i:02}-{scene}"
            cards.append(
                f'<a id="{key}" href="T90-{key}.mcs" download><img alt="" src="LCD/T90-{key}.png">ST{i:02} {stage} · {label}</a>'
            )
    template = (
        Path(__file__).with_name("stage_state_guide.html").read_text(encoding="utf8")
    )
    html = (
        template.replace("@CARDS@", "\n".join(cards))
        .replace("@STATES@", json.dumps(lookup))
        .replace("@ROM@", T90)
    )
    with ZipFile(output, "x", ZIP_DEFLATED) as z:
        z.writestr("index.html", html)
        z.write(report, "audit.csv")
        for name, data in files.items():
            z.writestr(name, data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("reviews", "report", "output"):
        parser.add_argument(arg, type=Path)
    package(**vars(parser.parse_args()))
