# T112 endings, prologues, credits and the last talk

Input: T111. Output SHA-256: `5a5561e850ad7db6a6866d4312419e3441a64ff6ba9d99036e1d71dd3a7c2dbc`.

## What was wrong

- The pictures of the endings, prologues and credits (26) had the plain conversion with false colours, partly mixed with stage tiles.
- The hook recognised a stage by one map cell. The talk after the last fight scrolls the map, so the stage lost its colours there; behind an ending picture a stage was "seen" and overwrote it.
- In the talk both fighters were in one colour. A new pose took about six frames to arrive, with old and new pieces mixed.
- Letters in these scenes could show pieces of older tiles.

## Changes

- `data/palettes/t112.txt`: materials for the 26 pictures, by hand; `tools/ending_colours.py` encodes them (12 rows of 16 colours).
- `src/pictures.asm`: recognises a picture by two tiles, checks a sum over all of it, converts it to its own tiles and shows it at once. Fades and side bars included.
- `src/battle_map.asm`: four map cells say whether a stage is shown; every hook uses this flag (`D086`).
- `src/talk.asm`, `src/talk_stubs.asm`: fighter palettes in the talk. Tiles are ready before the sprites are published, as T111 does in fights.
- `tools/talk_colours.py`, `data/palettes/t112_talk.json`: 118 tiles of poses that only the talk uses, in a small table in bank 02.
- Text and rules are unchanged. RAM D086-D0AF, B300-B7FF are used (the latter only while a picture is shown).

## Checks (emulator core)

- Seen in game: 12 endings, 12 prologues, the credits to the end, the talk on routes 0, 1, 3, 4, 5, 7, 9, 10.
- Talk, 400 frames: frames in which most tiles belong to another pose went from about half to at most 3 per route, as sampled at the frame border.
- Fights: no torn frames on routes 2 and 8 (1500 frames); fight loops per 900 frames equal to T111 within 1 % (four pairs).
- Up to 231 of 14,080 dots in a picture get a near colour instead of the wanted one, because a tile has one row.
- During the first frames of a fade-in parts of the picture or stage are still being loaded.
- Not coloured: the opening film and the small Felicia on the moon.
- Not run: Mednafen harness, hardware.

## Build

1. `tools/talk_colours.py T111.ws captures/ work/ talk.csv` (captures and label cache are private)
2. `tools/rebuild_t112.py T111.ws pictures.pkl talk.csv T112.ws`, which checks the hash.

The captures hold game tiles and stay out of the repository.
