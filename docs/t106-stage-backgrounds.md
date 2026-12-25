# T106 battle backgrounds

All eight battle backgrounds are drawn again from the Saturn pictures. Input: T105 revision 8 (`9f434241…f7a7b`). Output SHA-256: `e7e08889f6a1569ed45a5ea40a67c7309e2bda27b9f76395d258f769d13aceb8` (revision 5; earlier: `ffaf4d89…1dec8d1`, `e3155dee…1e9d156`, `744f9e89…a9905ba`, `2e686cdb…a519e4`).

## What was wrong

Since T77 a cell could only share a tile with cells that had the same monochrome pattern on the WonderSwan. Many cells therefore ended up as flat 8×8 colour blocks. The whole Saturn map scaled from 640×384 to 288×208 lines up with the WonderSwan map, so it can be the picture itself.

## Method

1. `tools/stage_targets.py` scales the Saturn maps and adds guests that the maps lack: Saturn captures for the toy shop, Chinatown, cavern and mansion figures, Saturn sprites for the ski children, elephant head, marching guests and skeletal horse. Around the ski map's drawn area the disc repeats its border pixels; a soft sky replaces them.
2. `tools/stage_fit.py` assigns 936 cells to 673–737 shared tiles (with flips) and 8 palettes (4 × 15 and 4 × 11 colours).
3. `tools/stage_encode.py` writes maps, tiles and the 16 brightness tables into the T90 layout.
4. `tools/rebuild_t106.py T105r8.ws pictures/ out.ws` runs the fit and checks the hash (about 80 seconds on four cores).

The pictures derive from the game discs and are not in the repository.

## More tiles (revision 5)

Bank 1 holds 482 tiles, which limited revisions 1 to 4. In a battle the slots 1 to 191 (bar), 1 to 255 (mansion) or 1 to 223 (other stages) of bank 0 only held copies of the monochrome stage tiles, and no map or sprite was seen using them. The game streams its own tiles from slot 219 or later (descriptor word 27).

- `src/stage_tiles.asm` detours the rolling 2bpp to 4bpp conversion at `0341` in all 17 copies of the colour hook. When a battle map appears it copies the stage's extra tiles by DMA once, then skips those slots. On other screens the conversion runs as before.
- Banks 03 and 04 hold the extra tiles, 16 KiB per stage. The first word is the slot limit.
- Tiles in the top map row stay in bank 1, because the hooks recognise a battle map by that bit.
- State: `0000:8388` (owner) and `0000:838A` (limit).

The hook does less work while a battle opens, so the fight runs up to 10 frames earlier (2 later on one route) than in revision 4. Input at the same frame can therefore meet a different opponent move.

## Lighting fix

When the brightness changes, the game writes its monochrome shades into entries 0–4 of the four stage palettes and `stage_light.asm` restores the stage colours. The hook recognised a battle map by column 0 of the display map. The camera clears that column at the right end of a map, so the restore was skipped and parts of the scene turned pale purple (also in T105, for example Gouki against Ibuki on the beach). The hook now tests column 8, which stays filled at both ends. One byte changes at `0x37FF75`.

## Checks

- Revision 1: nine routes in Beetle WonderSwan cover all eight stages, with walking, jumping and attacks (45 moments). Tiles and palettes in RAM equal the cartridge each time.
- Visible background pixels equal the decoded cartridge in 44 moments. The other one, Dan's jump, differs in a similar number of pixels on T105 too, because the capture falls in the middle of a camera and sprite update.
- Game memory is identical to T105 at all 45 moments, so game progress and speed do not change in these runs. Fighter palettes are identical too.
- Revision 5: 45 moments on nine routes. Both tile areas and the palettes equal the cartridge in all 45. Background pixels match in 43; the other two differ only in the top eight lines. Counted over 420 successive frames on each of six routes, frames with such differences are as frequent as in revision 4 (4 to 6).
- Revision 5 against revision 4 without input, 950 frames on nine routes: the game's work RAM is the same after a shift of a few frames, apart from single samples taken in the middle of an update.
- Eight routes with attacks for 9,000 frames each never used the new slots from the foreground or a sprite. Three of them left the battle; the win screen and the next battle were viewed on the bar route.
- Revision 4 refits every stage except the beach. It weighs the average tone of each 4×4 dot block more and gives more weight to the mansion door and chandelier, the furnace ceiling, the Chinatown gate, the cavern wagon and the toy shop signs. The nine routes give the same result as for revision 3.
- Revision 3 changes every stage except the toy shop and the mansion. The same nine routes (45 moments) were run again: tiles and palettes equal the cartridge, game memory equals revision 1, and background pixels match in 44 moments (Dan's jump as above).
- Only banks 03, 04, 0A, 0B, 0D to 1F, 37, 3D and the header checksum differ from T105.
- Not run: the Mednafen/emucap harness and hardware.

## Guests

Some T105 guests are animated sprites on Saturn, so the scaled maps lack them. `tools/export_stage_guests.py` exported 13 of them from the disc (#131). They are drawn onto the 640×384 map and scaled with it.

- Placed by matching the sprite with a Saturn screen: beach Blanka in the snake's mouth, both Chinatown diners (long hair, red headgear), the cavern pigs.
- Placed from their T105 position: the barman, the lift passenger and the three furnace hall guests. The WonderSwan furnace hall lies about 9 pixels further right than the Saturn map, so its guests move left by 9 pixels to fit the chair and the window.
- Taken from the Saturn captures: the igloo diners, the guests on and under the beach elephant, the elephant's head and the clouds behind it. Clouds past the edge of the capture are mirrored or faded.

T105 drew Blanka at the hut and the red-haired diner to the right of the lantern. They now stand where Saturn shows them.

## Known limits

- Eight palettes per stage are now the main limit: the moon in the cavern and some skies still show faint steps.
- While a battle fades in, the upper lines can flash for single frames, as in earlier revisions.
