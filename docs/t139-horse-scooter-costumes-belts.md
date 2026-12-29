# T139 Ken's horse, Sakura's scooter, nurse, Zangief's costumes, Leo, belts

Input T117, output SHA-256 `8f0e2948a7d8113f7229327679b0664610114f2c73efb7ab9b85d52ee41f953f`, 8 MiB. Built like T138; the painting is in `data/palettes/t132.json`.

## Small fighters

- Ken's horse (5 poses): lighter muzzle, white teeth, dark nostrils, yellow leather saddle, the rider's trousers red. White and grey are two unused colours of Ken's palette.
- Sakura: scooter with dark tyres, white hubs and red body, also in 25 poses where Sakura gets off (it was in skin colour there); skirt, legs and hands apart. Tennis racket with red frame, headband, whole skirt.
- Morrigan as a nurse (17 poses): white cap (it had the colour of the hair) and dress, green syringe, steel stand, dark bat wings.
- Zangief: long hair in one piece, stone axe, fur; helmet, blue working trousers, belt and boots of the worker. Blue and grey are two unused colours of his palette.
- Gouki as Leo: maroon mane, dark red boots and loincloth.
- Ryu, Ken: the belt was a black bar. Now only the dark dots of the drawing are black, and the standing poses have the knot with two ends.

Original pictures were used for the belts, the nurse (cap, dress, syringe) and Leo. None were found for the horse, scooter, tennis and Zangief's costumes: those colours are chosen to fit the drawing.

## Tools

- `repaint_heads.py`: `line` keeps a black belt to the dark dots of the drawing.
- `rebuild_t132.py`: unused palette colours for Ken and Zangief besides Tabasa.

## Checks

Reported poses seen in running fights, except Ken's kicking horse (pose 9). Select screen of all twelve: at most 17 dots of a small fighter differ from T138. Torn frames: 0 on routes 2, 4, 6, 10. 22 patches applied and compared. pytest: 271 passed, 3 failed for the missing font Galmuri11.ttf as before. Not run: real hardware, Mednafen standalone, emucap harness.

Left: rare poses that were not captured; two tiles of Ken with one dot each of an unused colour.
