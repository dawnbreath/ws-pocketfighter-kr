# T114 select screen portraits and three credits pictures

Input: T113. Output SHA-256: `69eff76819f64e3cb61b4dc17a8c14e0b06ef8f928b1dcff445aee61b624af3b`.

## Changes

- The ten small portraits of the select screen shared one blue palette, Gouki and Dan were red. All twelve have hair, skin and clothes colours now (`data/palettes/t114.txt`, `tools/select_colours.py`).
- Credits (`data/palettes/t114_pictures.txt`): the second runner is Gouki, he had been painted as a girl. Zangief has bare fists, red wrist bands and a gold belt. Lei-Lei has her pale blue skin and red hat in both pictures, Morrigan and Chun-Li have bare hands.

## How it works

- `src/select.asm`: opening.asm treats the select screen as one more scene. It is known by two tiles and a map cell.
- Its colours use entries 5 to 15 of eight palettes. The hook writes 0 to 4, so nothing flashes during a fade.
- Three cells keep tile bank 0, because battle_map.asm looks at them. `src/select_keep.asm` keeps the resync away from these tiles and from those of Gouki and Dan.
- RAM D0CB is new. SCENE (D0BF) is 2 on this screen.

## Checks

- Every changed frame of fade-in, 14 cursor moves and fade-out, with Ryu and with Gouki: no wrong cells in the portraits.
- Point battle and free battle up to the next screen, credits to the title, three fights of 300 frames without torn frames.
- Not run: emucap harness (binary missing), Mednafen standalone for this build, real hardware.

## Left

- 210 dots of the twelve portraits and up to 115 of a credits picture have a near colour.
- The opponent cards of the point battle and the small fighter of GET CARD are still blue.
