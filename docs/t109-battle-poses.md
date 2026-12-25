# T109 attack and hit poses

Input: T108 (`24d49740…8722905b`). Output SHA-256: `9b981bc6ff998420a8271b1023ec080c58297be5104a4169a975893db2e0f9de`.

## What was wrong

T107 called poses without part colours rare. They were not. In random fights on four routes, a third or more of the fighter's coloured tiles were missing in 13.9 % of the samples: hit and knock-down poses, throws, many attacks and the costume attacks were all in the skin ramp. The colour tables had about 640 rows left, and the new poses need 20,738.

## Changes

- Both tables kept the 16-byte source of each tile beside its hash. They now keep the sum of its eight words and its last word. A row of the first table shrinks from 52 to 40 bytes, a row of the second from 52 to 40 including its hash. That gives 7,693 new rows without a larger ROM or another bank.
- `src/same_tile.asm` replaces the compare in the fight copier; `more_colours.asm` and `portraits.asm` read the short rows with `SHORT_ROWS`. Without the define they still build the older code.
- `tools/battle_colours.py` spreads the T105 materials to about 6,300 captured poses. Five poses have hand edits in `data/palettes/t109.json`.
- The most frequent tiles go in first. The rows that did not fit stand for 5.6 % of the frames of the new tiles.

## Build

1. Capture poses with a tile that no table holds (format in `tools/battle_colours.py`); here two random fights of 45 seconds on each of the twelve routes.
2. `tools/battle_colours.py T108.ws captures/ work/ poses.csv` (several minutes; `--only` limits it to some fighters).
3. `tools/rebuild_t109.py T108.ws portraits.pkl poses.csv out.ws`, which reads every row back and checks the hash.

Captures and the CSV contain game tiles and stay out of the repository.

## Checks (Beetle WonderSwan)

- New random fights that were not used for the capture, on the Chun-Li, Tabasa, Zangief and Ibuki routes: samples with a third or more of the tiles missing fell from 13.9 % (6,677 of 48,139) to 1.3 % (692 of 53,653). Tiles that are only skin do not count as missing.
- The short format alone, without new poses, gave the same picture as T108 in two fights.
- The 36 to 60 most frequent poses of every fighter viewed as pictures, and three random fights on screen.
- Speed: 18 pairs of 1,800-frame fights, 7.6 more frames with a state change than T108 (standard error 6.0), so no loss was measured.
- Select, versus and winner screens viewed again; two routes with 600 battle samples without use of the reclaimed T106 slots.
- Not run: the Mednafen/emucap harness and hardware.

## Known limits

- The materials of the new poses are assigned by a program. Single parts can be wrong, mostly in the costume attacks, which use the colours of the normal clothes.
- About 1 % of the samples still show a pose mostly in skin colours.
- Two old tiles have the same short row and went back to the plain colours. Of 206,076 hits when looking up 43,463 captured tiles for every fighter, 49 found the row of another tile.
- `check_t101.catalogue` reads the first table up to T108 only; `rebuild_t109.shown` reads the short rows.
