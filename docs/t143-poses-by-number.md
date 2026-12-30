# T143 Poses named by number

Input T117, output SHA-256 `cec682ee897d696310f6bba1aec5b986c61b5a2474cfa4eb499343297551f843`, 8 MiB. Built like T142. The palette is unchanged, only the painting in `data/palettes/t132.json` and two rules in `tools/repaint_heads.py`.

## Tool

- `line()`: black no longer decides the material of an outline. T142 gave Ken a second ramp with black, and his belt turned blue with it. This was a fault of T142.
- `"= x0,y0 x1,y1"` keeps a box exactly as edited: no joining, no eyes.

## Painted

- Ryu 2, 9, 12, 16, 19-21, 25, 31-33, 38-43, 48, 50, 57, 59, 60, 62-65: gi, head band apart from the hair, belt, eyes.
- Ken 2, 5, 7, 14, 19, 23, 27, 31, 33, 35, 38, 42, 44, 49, 50, 54, 56, 59, 60, 62, 67, 71-79, 86, 87, 92, 94, 95, 98, 99, 101, 106, 109, 120, 123, 127, 128, 131, 146: black belt, gi, arms, hair, faces; black and white football boots in 109.
- Gouki 12, 13, 38, 42, 49, 85-87, 90, 94, 101, 109, 110: sleeves, arms, faces, sword guard, steel shield. The round shape in 49 is Leo's face; T142 took it for the shield.
- Zangief 28, 31, 32, 40, 42, 43, 46, 48, 50-54, 58, 64, 66, 69, 71-73, 90, 91, 99, 102: chest hair, trunks, boots, bear and ape fur, steel drill.
- Lei-Lei 56, 69. Chun-Li 15, 23, 38, 47, 48, 51-53, 56, 63, 69, 77, 80, 85, 86, 90, 96, 99, 100, 102, 106.
- Felicia 14, 76, 83, 88, 89, 91, 94, 101, 104, 107, 108, 121.
- Tabasa 4, 9, 12, 14, 22, 24, 25, 27, 31, 33, 34, 43, 48, 51, 53, 55, 67, 71, 73, 75, 85.
- Ibuki 10, 12, 25-31, 38, 44, 46, 49, 51, 53, 56, 57, 59, 65, 70, 85, 95, 104, 105.

Looked at and left as they were (listed above with the others): Ken 14, 75, Chun-Li 47, 102, Ibuki 10, Gouki 86; also Zangief 84, 98. The other 183 poses changed.

## Chosen, no recording found

Yellow cloud and wooden counter of Lei-Lei 69 and 56; green, orange and red costumes of Felicia 76, 83, 91, 94, 108, 89; blue fish and armour, bone dragon and gold star of Tabasa 24, 48, 51, 55, 67, 85, 4, 31; blade colours of Ibuki 31, 57; red trunks and boots of Zangief 102.

## Broken pictures

Zangief 68, 78, 80, 82-84, 86, 87, 89, 97, 98 and Ken 117, 145 are captures taken while the game was still loading the tiles of the next pose. They are faults of the overview pictures, which now leave them out.

## Checks

Seen in running fights: all poses above except Ken 78, 131, 146, Chun-Li 15, 56, Felicia 76, 104, 108, 121, Tabasa 25, 71 and Ibuki 10, 95; Ken 109 and Chun-Li 47, 102 in the build before the last touch-up, which changed only Zangief 28. Select screen: portraits unchanged, small fighters differ only in Ken, Chun-Li and Ibuki. Versus on route 8 runs. Torn frames: 0 on routes 1 to 6 and 10. 26 patches applied and compared. 11 of the repainted tiles keep other colours (8 in T142); most are nearly plain. pytest: 271 passed, 3 failed for the missing font Galmuri11.ttf as before. Not run: real hardware, Mednafen standalone, emucap harness.
