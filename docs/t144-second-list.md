# T144 Second list of poses, and costumes from arcade recordings

Input T117, output SHA-256 `32f32abc05aba04285f39ca28b4ff85dc537e34dc735cb60041cc094aa4580ed`, 8 MiB. Built like T143.

## Palette

Dan: unused indices 8 and 12 are now `fff` and `e92` (white and gold for his stage suit and kimono). The other palettes are unchanged.

## Colours taken from recordings of the arcade game

- Dan 99, 135: white stage suit with orange-gold stripes and collar, black sunglasses, white stand, black microphone. 109: white and gold kimono, white socks.
- Ibuki 12, 21, 23, 28, 51, 59, 84, 91, 96: red lining, white instrument. The green kimono was not checked against a recording; it is purple there, see T145. T143 painted the instrument of 12, 51 and 59 yellow; that was wrong.
- Zangief 29: brown gorilla with a tan face, grey club.
- Tabasa 48, 72: blue robot with red hat and feet. 71: white coat, red hair. 81: black robe, white slash. 24, 55, 85: purple dragon. T143 painted the dragon of 24 and 55 blue; that was wrong.
- Sakura 6, 57, 62, 64, 65, 84, 87, 103: yellow bag. The same bag in 37 and 75 is still blue; they were not on the list.
- Chun-Li 41: grey launcher.

## Chosen

- Chun-Li 41, 65, 70, 145: the uniform is green in the arcade game. Her palette has no green and no free index, so it stays blue.
- Gouki 90: white sleeves. Dan 123: gold megaphone. Felicia 94: green and black robe. Sakura 89, 100, 102, 109, 111, 112, 119: white top, navy trousers. Chun-Li 15, 32, 97: white swung object. No recording found.
- Ibuki's bracelets are reddish and her top mustard, as asked.

## Painted

- Ryu 16, 18, 23, 25, 27, 33, 50, 63, 69, 75, 76, 81, 82, 83, 85, 86, 91, 92, 99, 100, 101, 102, 103
- Ken 5, 12, 21, 22, 23, 26, 31, 38, 39, 42, 49, 57, 60, 64, 67, 68
- Gouki 16, 90, 101, 110, 115, 116
- Zangief 2, 13, 18, 20, 21, 26, 27, 29, 34, 51, 52, 54, 60, 66, 71, 72, 74, 91, 92, 95, 96, 98, 99
- Lei-Lei 34, 41
- Chun-Li 15, 21, 23, 32, 34, 41, 44, 58, 59, 61, 62, 65, 67, 70, 76, 78, 81, 87, 88, 89, 91, 93, 97, 98, 101, 106, 107, 112, 114, 116, 118, 120, 132, 133, 145
- Felicia 28, 31, 32, 39, 40, 48, 92, 93, 94, 97, 108, 115
- Tabasa 4, 19, 22, 23, 24, 30, 31, 32, 33, 34, 35, 37, 40, 44, 48, 49, 52, 54, 55, 56, 57, 58, 59, 60, 68, 71, 72, 73, 81, 84, 85
- Ibuki 10, 12, 21, 23, 25, 26, 31, 32, 35, 50, 56, 57, 74
- Sakura 6, 9, 11, 14, 21, 22, 23, 25, 27, 28, 30, 41, 42, 43, 44, 45, 47, 48, 49, 51, 52, 54, 55, 56, 57, 58, 59, 61, 62, 64, 65, 69, 70, 72, 73, 74, 77, 80, 81, 82, 84, 86, 87, 89, 91, 92, 93, 94, 97, 100, 102, 103, 104, 109, 112, 114, 116, 117, 118, 119, 120
- Morrigan 8, 13, 14, 15, 18, 29, 32, 41, 46, 48, 50, 55, 56
- Dan 4, 9, 10, 12, 14, 15, 29, 30, 31, 32, 33, 34, 35, 36, 38, 39, 41, 42, 44, 46, 47, 48, 49, 53, 55, 56, 59, 61, 62, 64, 66, 67, 68, 69, 74, 75, 77, 81, 87, 88, 89, 91, 93, 95, 96, 97, 98, 99, 104, 105, 109, 113, 114, 115, 118, 122, 123, 131, 132, 135

## Left as they were

Looked at, not changed: Zangief 93, 94, 97 (captures taken while tiles were loading), Ibuki 28, 84, 91, 96 (kimono and instrument already right), Sakura 31, 108, Tabasa 21. The other 295 of 305 poses changed. Zangief 98, Felicia 97 and Chun-Li 118 are also such broken captures; the parts that belong to the fighter were painted.

## Checks

Seen in running fights on this build: all listed poses except Ryu 102, Chun-Li 15, 32, 87, 97, 114, 145, Felicia 108, Tabasa 23, 71, 72, Sakura 9 and Dan 131. Torn frames: 0 on routes 1 to 6 and 10. Versus on route 8 runs. Select screen: the portraits are unchanged. 27 patches applied and compared. 13 of the repainted tiles keep other colours (11 in T143). pytest: 271 passed, 3 failed for the missing font Galmuri11.ttf as before. Not run: real hardware, Mednafen standalone, emucap harness.
