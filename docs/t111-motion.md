# T111 mixed pictures during motion

Input: T110. Output SHA-256: `ca11a27fe7b723cc17ae600f1b8a6ef9f4bbb654b4a552f39a38c35ef008413d`.

## What was wrong

- On a change of pose the new sprite layout was shown first. The tiles were looked up and converted after VBlank had begun, and that ran into the visible lines. For one frame pieces of the old pose stood in the new layout. T101 already had this.
- The game set the sprite count to 0 while it built the sprite table. When the display read the table at that moment, both fighters vanished for one frame.
- Outside battles the copy of text tiles to the shown 4bpp tiles stopped 255 frames after a scene change, so later letters and the arrow showed pieces of old tiles.

## Changes

- `src/ready_tiles.asm`: tiles are converted into RAM C000 before the sprites are published. In VBlank the hook only moves the changed tiles (4bpp and 2bpp). The sprite table is built at D200 and copied once complete, not on the lines where the display reads it.
- `src/copier_skip.asm`: the original copier returns at once when the tiles have been moved.
- `fight_sync`: ready tiles are always moved by the VBlank interrupt, before its background work.
- `src/menu_tiles.asm`: the copy of text tiles goes on for as long as no battle runs.
- RAM C000-D3FF is used. It was zero in T110 through menus, fights and round ends on four routes.
- Colours, text and rules are unchanged.

## Checks (emulator core with counters)

| | T110 | T111 |
|---|---|---|
| Torn frames, route 2 / route 8, 1500 frames each | 15 / 35 | 0 / 0 |
| Frames with more than 8 stale fighter lines, 8 fights | 46 to 111 per fight measured | 0 |
| Frames without any sprites, 1000 frames, routes 1 / 11 | 5 / 1 | 0 / 0 |

- Fight loops per 1500 frames: about 1 % fewer than T110 in the compared fights.
- Up to 8 of the drawn lines can still be stale in about 1 % of the frames.
- Not fixed: the text on the change to the winner screen can show old pieces for up to about half a second, as in T110.
- Not run: Mednafen harness, hardware.

## Build

`PYTHONPATH=tools:tools/mock python tools/rebuild_t111.py T110.ws T111.ws`
