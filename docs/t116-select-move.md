# T116 cursor moves on the select screen, group picture of the credits

Input: T113 (`tools/rebuild_t114.py` builds T116 now). Output SHA-256: `7c35c24b1c45966f7b9c5f8aa3a54cc4901e51a50755fedecd30840db5561ec4`.

## Cursor moves

The game brings the tiles, the map and the sprites of another fighter in different frames. Our colours followed each on its own, so for 1 to 5 frames per move the large portrait was a mixture and the small fighter had the colours of the other one. `src/select_move.asm` (bank 09, called from portraits.asm):

- New portrait tiles stay hidden until the old map has gone. The old portrait is blanked, then colours and tiles change together. The picture is empty for about two frames.
- The small fighter keeps its colours until the first tiles of the next one arrive.
- The game shows a pose first and moves its tiles one frame later. The conversion now reads the buffer of the game (slot 87 at 0500) when the sprite table has changed, and does all tiles at once.
- RAM 8240 to 8248 is new.

## Credits, seven fighters

Lei-Lei has white sleeves (they had been painted yellow), purple hair and a red robe; Sakura and Chun-Li have brown hair; Ibuki has separate hair, skin and clothes; stray green and blue dots of the background are gone. 298 dots of this picture have a near colour.

## Checks

- 80 moves with random speed, all twelve fighters, every changed frame viewed: one frame with a mixed portrait, after a very quick second move.
- Fade-in, choice of Ryu and Gouki, point and free battle up to the next screen, credits to the end, three fights of 300 frames without torn frames.
- Not run: emucap harness, Mednafen standalone, real hardware.
