# T141 Costumes after the arcade game, eyes in all faces, silver sword

Input T117, output SHA-256 `f730142baecab8bb06f59973a1f640508266b6115c17727780c39e1ac6c18e9b`, 8 MiB. Built like T140; the painting is in `data/palettes/t132.json`.

## Small fighters

Compared with public recordings of the arcade game: Ken's horse, Zangief as a caveman, Tabasa's staff with teeth and cat, Chun-Li in blue trousers and in the swim ring, Lei-Lei's noodles, saw and pandas, Ibuki as a geisha, Sakura as a bunny, Morrigan 54, Gouki 59.

- Ken's horse (5 poses): straw hat in skin colour, yellow hair, bare arms, blue jeans, brown boots, red-brown horse.
- Zangief: trunks end at the legs; caveman with long brown hair and red loincloth.
- Tabasa: purple cat head with white teeth and yellow eyes, yellow stick; blue-grey cat on red legs.
- Chun-Li: trousers and beret blue, guns and smoke grey, dark boots; yellow ring, blue skirt, white top.
- Lei-Lei: white apron and noodles, bowl with soup, dark saw blade, black and white pandas, wooden cart.
- Ibuki: white face, black hair, green kimono, golden belt, red hem; the kite is white paper.
- Sakura: bunny with bare arms and tights; sliding pose sorted.
- Gouki: black body with red flames; chin of 142 and 143; Leo's sword and slash silver.
- Morrigan: skin colour for faces that had the colour of the hair (6, 12, 15, 18, 27, 54).
- All twelve: dark eyes and brows (rule `eyes`), Ryu 68, 111, 112, 133, 137, 146, 159 by hand.

Chosen, not taken from a recording: green for Felicia's costume in 72 (asked for), silver of the sword (asked for).

## Tools

- `repaint_heads.py`: option `eyes` makes the dark dots inside a face near the hair black.
- `rebuild_t132.py`: colours for unused palette indices of Chun-Li, Ibuki, Gouki; new ones for Ken and Tabasa.
- `rebuild_t122.py --swap`: the same colour swaps for rows that no capture shows, so a reused index gives no stray dots there.

## Checks

Costumes of all fighters seen in running fights; not met there: Chun-Li 37, 105, 123, 127, 138, 145; Zangief 52, 147; Ibuki 21, 23, 59, 60, 84, 91, 96; Gouki 139; Tabasa 42, 45, 49, 52, 79, 80. Select screen: portraits unchanged, small fighters differ only where repainted. Versus on route 8 runs. Torn frames: 0 on routes 1 to 6 and 10. 24 patches applied and compared. pytest: 271 passed, 3 failed for the missing font Galmuri11.ttf as before. Not run: real hardware, Mednafen standalone, emucap harness.

Left: rare poses that were not captured; 8 tiles whose hash is shared with another tile (8 before too).
