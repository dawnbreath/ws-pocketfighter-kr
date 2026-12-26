# T110 clothes and accessories against skin

Input: T108 with the poses of T109. Output SHA-256: `a1a181d8fcd40f9a999880f7abbcd35840cdfcbefaeef0b99d0290085c067df7`.

## What was wrong

- In many poses gloves, belts, boots, beards, hats or parts of the clothes had the colour of the skin beside them, or a square of one colour ran over both.
- The gloves of Gouki used browns that were nearly those of his skin.
- The colour tables are full. T109 kept every older row and gave the rest of the room by frequency only, so frequent new poses stayed in the skin ramp while rows of rare tiles, or rows that change a few pixels, held the room.

## Changes

- `data/palettes/t110.json`: hand edits for 222 frequent poses of the twelve fighters, set against the Saturn drawings by eye. `O>M` repaints only what had material O. `tools/repaint_colours.py` copies each changed pixel to other poses that show the same 9 × 9 pixels around it.
- Gouki's glove colours are now a dark maroon (934, 612, 301) in all hook banks and for the small fighter.
- `tools/rebuild_t110.py` lets all 43,479 wanted rows compete for the 30,284 places: frames in the captures times pixels that change, plus 2,000 points for the rows of T108 (basic moves) and for hand edits.
- No change to game code.

## Build

1. Capture whole poses, not only those with unknown tiles; here three random fights on each of the twelve routes, together with the captures of T109.
2. `tools/repaint_colours.py T109.ws captures... --output painted.csv`
3. `tools/rebuild_t110.py T108.ws portraits.pkl poses.csv painted.csv out.ws captures...`, which reads every row back and checks the hash.

Captures and CSV files contain game tiles and stay out of the repository.

## Checks (Beetle WonderSwan)

- Eight new random fights that were used neither for the edits nor for the room: pixels per tile that differ from the wanted colour fell from 1.323 (T109) to 0.203. The wanted colours are those of this change, so this measures the room and the edits, not taste.
- The same measure without the new ranking was 0.443, and unedited basic moves had lost colours. With a bonus of 500 walking poses of Ryu lost theirs, hence 2,000.
- Viewed: the 64 most frequent poses of every fighter, before and after for the edited poses and for the most changed unedited poses, eight fights on screen, select and versus screens on four routes.
- Four routes with 500 battle samples without use of the reclaimed T106 slots.
- Speed: six pairs of fights, 7 fewer frames with a state change per pair out of about 1,570, within the spread between fights.
- Not run: the Mednafen/emucap harness and hardware.

## Known limits

- Rare poses and costume attacks can still be partly in skin colours; 73 small repainted tiles have no row.
- Some rare poses lost colours that T109 had, in exchange for more frequent ones.
