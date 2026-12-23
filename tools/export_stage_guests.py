"""Export the background guests that T106 lacks from the Saturn data track.

Writes one transparent PNG per guest at the disc's own size. The pictures come
from the game disc: keep the output folder outside the repository.
"""

import argparse
from pathlib import Path

from saturn_stages import stage_actors, stage_files

GUESTS = {
    0: {0: "bartender"},
    2: {3: "hut-diners", 8: "lift-passenger"},
    3: {20: "hut-blanka", 29: "hanging-guest", 34: "seated-swimmer"},
    4: {8: "right-diner", 32: "counter-guest", 44: "long-haired-diner"},
    5: {0: "swordsman", 17: "kneeling-guest", 29: "alcove-figure"},
    6: {19: "resting-animal"},
}


def export(track: Path, output: Path) -> list[Path]:
    output.mkdir(parents=True, exist_ok=True)
    pacs = stage_files(track)
    written = []
    for stage, names in GUESTS.items():
        for frame, image in sorted(stage_actors(pacs[stage], set(names)).items()):
            path = output / f"ST{stage:02}-{frame:03}-{names[frame]}.png"
            image.save(path)
            print(path.name, *image.size)
            written.append(path)
    return written


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("track", type=Path, help="Pocket Fighter (Japan) track 1 .bin")
    p.add_argument("output", type=Path)
    a = p.parse_args()
    export(a.track, a.output)
