# T113 opening film, missed ending pictures and screen changes

Input: T112. Output SHA-256: `b9dd2a4f521a74aea45299d3b1c63b8bb6443e47c21b5522e725bff195d59519`.

## What was wrong

- The opening film, the title and the small Felicia on the moon had the plain conversion.
- Five ending pictures had been missed in T112: two of Ken, two of Morrigan, one of Ibuki.
- The demo fights before the ranking had fighters in one colour.
- The first frames of menus, talks and pictures showed pieces of older tiles.
- In each step of a fade the sides of a story picture flashed orange for one frame. The black window of the story was dark red, the white one yellow.
- Before the credits the screen was filled with a pattern of dots; the sides of Ibuki's prologue stayed black during its fade-in.

## Changes

- `data/palettes/t113.txt`, `tools/opening_colours.py`, `src/opening.asm`: materials for the scenes of the film and the title. A scene is recognised by two tiles, its tiles, maps and colours are written on the white screen before it. Felicia has the tiles and colours of the fights.
- `data/palettes/t113_pictures.txt`: the five pictures, in the format of T112. The table of pictures moved to 0B:EA20.
- `src/blank_screen.asm`, `src/blank_resync.asm`: on a screen of one colour four times as many tiles are converted, for five VBlanks. Empty tiles 383 and 511 are cleared.
- `src/demo_names.asm`: fighters of a demo fight from the numbers of the game, as it has no names on the screen.
- `src/ranking.asm`: the tiles of the ranking against the backdrop of the title.
- `src/picture_end.asm`, `src/picture_sides.asm`, `src/neutral_row.asm`: the hook leaves the rows of a shown picture alone; palette 9 is neutral while the text frame is shown.
- Text and rules are unchanged. RAM D0B0-D106 is used.

## Checks

- Emulator core, seen in game: the film three ways (after power-on, after the ranking, after the credits), title, menus, demo fights, ranking, 12 prologues, 12 endings from the last talk to the credits.
- Fights: no torn frames on the 12 routes (300 frames each); on routes 0 and 9 the fight loop runs as often as in T112 and no stale line is drawn (300 frames each).
- Mednafen 1.29.0, stand-alone, without input: film, title and demo fight.
- Not run: the emucap harness (its binary was not available), hardware.

## Known

- The menu comes 0.16 s later and the story after the player select 0.2 s later than in T112, as tiles are prepared on the white screen.
- When one story picture replaces another in a white flash, pieces of the new one are visible for one or two frames.
- Up to 280 of 14,080 dots in a picture get a near colour instead of the wanted one.
- The title of the ranking is incomplete for about 0.1 to 0.2 s after a demo fight.
- The prologue of Ibuki starts with four or five frames in which the window is black on the white screen.

## Build

`tools/rebuild_t113.py T112.ws opening.pkl pictures.pkl T113.ws`, which checks the hash. The captures hold game tiles and stay out of the repository.
