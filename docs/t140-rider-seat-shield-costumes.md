# T140 Rider, scooter seat, shield, remaining costumes

Input T117, output SHA-256 `a5ac0e6372a5aad055e39c4f3df2e3854e9695179afe9228fcb3f994e4c44c85`, 8 MiB. Built like T139; the painting is in `data/palettes/t132.json`.

## Small fighters

- Ken's horse (5 poses): white trousers, red shirt, leather boots; no red left on the back of the horse.
- Sakura's scooter: black seat as asked, also in the poses where Sakura gets off; white sock, thigh and calf in skin colour.
- Gouki as Leo (7 more poses): golden shield, steel sword and slash, maroon mane, dark red loincloth and boots. Carpenter: wooden hammer and logs, red hair, grey belly band. Golden folding screen. Diver: red hair.
- Morrigan as a nurse (11 more poses): white cap and dress, pink stockings, steel wheelchair and mop, green syringe.
- Dan as a singer: suit and fringes in one colour. Chun-Li as a dancer: bodice. Zangief: burning fist.

Gold is palette index 8 of Gouki, which was nearly unused. The shield follows artwork of Leo. The seat is as asked; the other colours are chosen to fit the drawing.

All captured poses of the twelve were looked at; Ryu, Lei-Lei, Felicia, Tabasa and Ibuki needed no change.

## Tools

- `rebuild_t132.py`: gold for Gouki; `BUILT` holds palette colours an earlier build had changed already.

## Checks

Edited poses seen in running fights, except the two of Chun-Li (80, 87) and those not hunted for (Gouki 104, 107, 178, 183, 184, 222, 268; Morrigan 222; most dismount poses). Select screen of all twelve: at most 3 dots differ from T139. Versus on route 8 runs. Torn frames: 0 on routes 1 to 6 and 10. 23 patches applied and compared. pytest: 271 passed, 3 failed for the missing font Galmuri11.ttf as before. Not run: real hardware, Mednafen standalone, emucap harness.

Left: rare poses that were not captured.
