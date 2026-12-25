# T107 round-end colours, gems and portraits

Input: T106 revision 5 (`e7e08889…3aceb8`). Output SHA-256: `961d38add61605805b49ad0595e985369e9c27cbb6701fbf43e3191b8ab97012`.

## What was wrong

- A KO removes the HUD. The colour hook finds the fighters by their HUD names, so both fell back to the red and blue ramps until the next round.
- Knock-down and win poses had never been captured, so their tiles had no part colours.
- The falling gems were black and white.
- Winner, select and versus portraits mix three palette rows in one drawing. One row was brown and two were red, which gave brown squares on pink skin.

## Changes

- `src/round_end.asm` keeps the last pair of palette rows (`0000:838C`, `0000:838E`) while the battle map is visible, fades them with the scene and writes the gem colours to entries 5–15 of palette row 15.
- `src/stage_tiles.asm` with `KEEP_COLOURS` leaves the last fighter tiles alone when the fight copier stops. Without the define it still builds the T106 code.
- `src/more_colours.asm` searches a second colour table in banks 05–08 (4,183 rows). The first tables are nearly full. A bitmap per shard turns away tiles that are in neither table.
- `tools/round_end_colours.py` spreads the T105 materials to the round-end poses. Hand edits are in `data/palettes/t107.json`, keyed by a hash of the pose.
- Gems: square red, diamond yellow, circle blue, the same as the gauges they fill. Diamond and circle share their edge-on frame, which is silver.
- All three portrait palette rows use the same skin ramp.

## Build

`tools/round_end_colours.py T106r5.ws captures/ work/ poses.csv [T105 captures]` (about two minutes), then `tools/rebuild_t107.py T106r5.ws poses.csv out.ws`, which checks the hash. Captures and the CSV contain game tiles and stay out of the repository.

## Checks (Beetle WonderSwan)

- Twelve routes, one per player fighter, through three rounds with forced low health: KO, win pose and next round viewed.
- Four routes with 700 battle samples on the final build: no use of the reclaimed T106 slots. Eight routes with about 1,500 samples on earlier T107 builds gave the same result.
- Winner screen viewed on two routes with the final build and on more with earlier builds; two card battles (Ryu, Ibuki) compared with T106 on an earlier build.
- Speed: frames in which the battle state changed, 36 runs of 1,800 frames each for T106 and T107 with varied start times: 8.3 fewer of about 1,570 (standard error 4.5), or about 0.5 %.
- Not run: the Mednafen/emucap harness and hardware.

## Known limits

- Attack and hit poses that no capture reached are skin-coloured. They are not rare, see T109.
- Portraits use one skin ramp, without separate hair and clothes colours. The small loser on the winner screen keeps the red ramp.
- The speech balloon on the winner screen flickers, as in T106, and the white text is hard to read without it.
