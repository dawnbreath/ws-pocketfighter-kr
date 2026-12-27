# T119 square patches in the portraits

Input: T117. Output SHA-256: `64b3d15b8300b4c7119584de1fabaa8048be4d4b852f80181b8e27c4bb66a9ec`. T118 (credits costumes) is not in it.

Each 8x8 cell of a portrait has two of the four light shades, so the same skin or cloth is light in one cell and dark in the next. T108 gave each shade one colour, which showed as squares at the cell borders.

- `tools/portrait_colours.py`: for the materials in `even`, each field of a cell takes the ramp steps that agree best with its neighbours. Cells with the lightest shade stay as they are. An edit `@A x,y` fills between the black lines.
- `data/palettes/t119.json`: the materials of all twelve portraits again, with borders along the drawn lines. Examples: Chun-Li's fingers and thighs, Sakura's glove, Morrigan's chest, Dan's hairline and ear, Ibuki's hands and belt, Zangief's beard and wristbands, Ryu's cheek and glove, Ken's hairline and wrist band, Lei-Lei's hat, Felicia's ear, Tabasa's hat brim and sleeve, Akuma's hair tie.
- `src/versus_blank.asm`: the dark square in the "VS" letters is gone (it was there since T112). The empty cell of the letters is the tile that fills the hidden background columns.
- `tools/rebuild_t119.py` changes bank 09 only. T108 is still built from `t108.json`.

Viewed in the game: select screen (12 fighters), versus screen (6 routes, before the VS fix 6 and after it 3), winner screen (3 routes). Not run: emucap harness, Mednafen standalone, real hardware.
