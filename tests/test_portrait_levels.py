import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).parents[1] / "tools"))
from portrait_colours import DATA, FIGHTERS, colour, materials  # noqa: E402

SPEC = {
    "outline": "000",
    "base": "S",
    "materials": {"S": "1fdb 3eb8 4b74 5842"},
    "edits": [],
}


def test_shading_continues_over_a_cell_border():
    shade = np.ones((8, 16), int)
    shade[:, 8:] = 3  # flat skin that the second cell can only show darker
    shade[0, 8:] = 4
    assert (colour(shade, SPEC, 11)[1:, 8:] == "eb8").all()
    out = colour(shade, {**SPEC, "even": "S"}, 11)
    assert (out[1:, 8:] == "fdb").all()
    assert (out[0, 8:] != "fdb").all()  # its two shades stay apart
    assert (out[:, :8] == "fdb").all()  # cells with the lightest shade are kept


def test_fill_stops_at_black_lines():
    shade = np.ones((8, 16), int)
    shade[:, 5] = 6
    out = materials(shade, {**SPEC, "edits": ["@H 2,2"]})
    assert (out[:, :5] == "H").all() and (out[:, 6:] == "S").all()


def test_every_edit_names_a_material():
    specs = json.loads(DATA.with_name("t119.json").read_text())["portraits"]
    assert set(specs) == set(FIGHTERS)
    for spec in specs.values():
        for edit in spec["edits"]:
            assert edit.split()[0].lstrip("@~") in spec["materials"]
        assert set(spec["even"]) <= set(spec["materials"])
