# T138 Costumes of attacks, Ken's horse, Zangief's hands, Dan's hairline

Input T117, output SHA-256 `7fac8b948aee24efdff5a5375df7753739c8d7313d96914b37c83805b3ea31e5`, 8 MiB. Built with `rebuild_t119.py`, `repaint_heads.py`, `rebuild_t122.py --before ... --alone <all twelve>`, `rebuild_t132.py`.

## Small fighters

Boxes for 181 poses of ten fighters are in `data/palettes/t132.json`; edited dots spread to other poses with the same surroundings.

- Ken: the horse is brown with a dark mane in all five complete drawings (it had the red of the gi). No reference picture of it was found; the browns follow the shades of the drawing.
- Zangief: hands in light skin with their outlines, beard and trunks in more attacks, towel hat, helmet, flames, pickaxe.
- Dan: the hair reaches the forehead in one colour, no skin dots along the edge.
- Chun-Li, Sakura, Morrigan: costumes of attacks no longer in plain skin or hair colour (cheerleader, tennis, scooter, archery and others).
- Tabasa: 19 further poses; some for Gouki, Ryu, Lei-Lei.

## Tools

- `repaint_heads.py`: `M/3` paints only the given source shades. `join` gives an area between outlines one material where it is cut along sprite borders (not used for Ibuki, whose face got darker). `spread` puts hair on the dark dots at its edge. Plain tiles teach nothing.
- `rebuild_t122.py`: a tile shown by several fighters can have colours of its own for each. The row for all fighters moves to the second table. 7 tiles are left out (16 before).

## Checks

Select screen of all twelve (at most 31 dots of a small fighter differ from T137), versus screen on route 8 (same as T137), costumes in running fights. Torn frames: 0 on routes 1, 2, 4, 9, 10. pytest: 271 passed, 3 failed for the missing font Galmuri11.ttf as before. Not run: real hardware, Mednafen standalone, emucap harness.

Left: rare poses that were not captured, and poses only seen in incomplete captures.
