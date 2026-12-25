# T108 portraits, small fighters and the winner screen

Input: T107 (`961d38ad…8ab97012`). Output SHA-256: `24d49740073ab1d3b6819b6ea6eca11295acfff0075a6c8af93d3a218722905b`.

## What was wrong

- Portraits on the select, versus and winner screens used one skin ramp for hair, skin and clothes.
- The small fighters on those screens had the red, blue or skin ramp.
- The winner screen drew the portrait and the speech balloon in alternate frames, so the quote flickered and was hard to read.

## Changes

- `data/palettes/t108.json` splits each of the twelve portraits into materials, up to 11 colours each. `tools/portrait_colours.py` turns that and a private RAM dump into 4bpp tiles.
- `src/portraits.asm` runs from bank 09 at the end of the colour hook. It recognises a portrait by the hashes of two tiles, copies the coloured set and writes the colours to entries 5–15 of palette rows 4–6 (left) and 9 (right). Every tile is also checked by its own hash, so a slot that the game reuses returns to the plain conversion.
- One solid tile of Gouki's portrait lies in his hair and in his clothes. It has a colour of its own, and its upper cell uses palette row 10 or 11.
- The small fighters use the battle colour tables. `src/portrait_rows.asm` gives the hook their palette rows, so they fade with the scene. The twelve poses of the loser were missing: `tools/loser_colours.py` adds 176 rows to the second table.
- The slots of the right portrait stay empty until its tiles have arrived. The game shows its map earlier, which gave a short scramble of old tiles.
- Winner screen: `72`→`EB` at ROM `3D8F85` draws the balloon in every frame. It now covers the lower part of the portrait instead of flickering over it.
- In a battle the new code only finds that the battle map is on screen and returns.

## Build

1. `tools/portrait_colours.py dumps/ portraits.pkl`; `dumps/` holds `select_<fighter>.bin` and `versus_<fighter>.bin`, 64 KiB of RAM each.
2. `tools/loser_colours.py T107.ws dumps/ work/ losers.csv`.
3. `tools/rebuild_t108.py T107.ws portraits.pkl losers.csv out.ws`, which checks the hash.

Dumps, pickles and the CSV contain game tiles and stay out of the repository.

## Checks (Beetle WonderSwan)

- Select, versus and battle start viewed on all twelve routes, some on builds before the last speed and paint changes; fast cursor changes on the final build.
- Winner screen viewed for all twelve winners and all twelve losers, three frames in a row for two of them.
- Two card battles (Ibuki viewed), four routes with 700 battle samples each without use of the reclaimed T106 slots, and two KO routes.
- Battle speed, nine runs of 1,800 frames each: 1,564 frames with a state change in T107, 1,567 in T108.
- The versus screen takes 11–18 frames longer (about 0.2 s).
- Not run: the Mednafen/emucap harness and hardware.

## Known limits

- One frame of old tiles can still show at the top of the right portrait. T107 showed three or more.
- While the cursor moves, a portrait can have the previous colours for one or two frames.
- Diamond and circle gems share one edge-on frame with the same bits, so the tile lookup cannot give it two colours. It stays silver.
- Many attack and hit poses have no part colours yet. T107 called them rare; a random fight shows them in about a fifth of the samples. That is the next task.
- `ram[0xFF80:0xFFA0]` now holds a fighter palette before the battle too. Test scripts that wait for a battle this way must also check the battle map.
