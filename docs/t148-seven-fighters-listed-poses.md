# T148 Listed poses of Chun-Li, Morrigan, Lei-Lei, Tabasa, Felicia, Zangief and Ibuki

Input T117, output SHA-256 `58a09ba88682735e997bd08e0cd2f83be37193bc9a9a9efabd1bc9dad27982de`, 8 MiB. Built like T147.

- Chun-Li: bracelets in dark brown with white studs, brown trousers in every spinning kick, school socks and shoes apart from the legs, army outfit with skin-coloured arms and grey-white smoke.
- Morrigan: arms, hands and faces no longer black, pink or hair green, tail and hammer apart from hair and hands, dark shoes on the nurse outfit.
- Lei-Lei: thin lines between claws, around cuffs and around the saw in black. This is a rule (`outline` in `repaint_heads.py`), so it shows in every pose. Claws white and cuffs gold in 49 and 72, as in the portrait.
- Tabasa: robe, gold sash and wraps separated; robot with blue body, red hair and red collar.
- Felicia: 51 is a wolf costume (blue mane, white mask, green trousers, pink claws), 52 has black hair with pink ties. Colour 13 changed from fff to fc3 for the yellow parts; its old users moved to colour 5.
- Zangief: yellow belt and red trunks, red boots, dark hair and beard lines, wristbands. 102: yellow cloth with black marks, bare feet.
- Ibuki: gi, arms, wrist guards and feet separated.

Poses of the same move that were not listed follow the same colours (for example Tabasa's robot 94, 104, 113, 161 and the cat poses; Chun-Li 34, 71, 74, 75, 84; Morrigan 37, 41, 57, 66).

## Colours from the original and chosen colours

Seen in the arcade recording: Tabasa's robot, the cat of 32, 50, 60, 62, 65, 66, 70, 75 and 88 (a curled blue-grey cat, not an octopus), Felicia 51 and 52.
Different from the original on request: fish 24 blue and bone dragon 55 and 85 bone-coloured (both purple in the original), Zangief's boots red (dark brown there). Morrigan's nurse shoes and Zangief 102 were not checked against an original picture.

Listed but unchanged: Zangief 20, which was named as the model for the others.

## Checks

180 of 199 listed poses seen in running fights (two seeds). Not seen there, checked only in the pose preview: Chun-Li 15, 32, 37, 56, 92, 97, 123, 145, Morrigan 30, 31, Tabasa 20, Felicia 45, 47, 76, 108, Zangief 37, 38, 67, 102. Torn frames: 0 on all 12 routes. Versus on routes 5 to 11 runs. Select screen differs from T147 only in the small Lei-Lei and Zangief figures. 31 patches applied and compared. pytest: 271 passed, 3 failed for the missing font Galmuri11.ttf as before. Not run: real hardware, Mednafen standalone, emucap harness.
