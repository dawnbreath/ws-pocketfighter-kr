# T95 card labels

Build from the T94 image using Python, Pillow, NumPy and the two local Galmuri files under `fonts/`. The output path must be new.

```sh
python tools/rebuild_t95.py T94.ws T95.ws
python scripts/lint_ko.py --master text/master.json
PYTHONPATH=tools:tools/mock python -m unittest discover -s tests -v
```

| Input or output | SHA-256 |
| --- | --- |
| T94 | 61361f4a220204ada02c828806c61a4cf46a56ea1dbc13ce92103e5763790b82 |
| Galmuri11.ttf | 2c709890595668f7bdb6df408420fda957dde0288e95b31a1cc17a2ab98b4b4f |
| Galmuri11-Condensed.ttf | 7b433b4a007c36dfb535fdea11de3e4f4c8b641ab591ed05d3bc0a4bbd75eb5f |
| T95 | 418e968ed9035d2a2389dbcd86f5a81950babab84f90f2c5d40ed626fdbc2c50 |

The builder measures the ink at 12 px and rejects overflow. It retains sprite positions and tile counts. Label 131 shares a tile at F1:A5BB with 129. Only 131 points to the new copy at F1:FCEB. The stage colours and executable code are unchanged.

| Label | Change |
| --- | --- |
| 15, 17 | 이 and 회 provisionally stand for 이니셔티브 and 회복. Confirm the meanings in play. |
| 127 | 마이티 콤보 and 필살기. Preserve the level and OK? graphics and clear two leftover pieces of the adjacent title. |
| 131, 134, 170 | Fit 배리어블 콤보, 캐릭터 카드 and 바람가르기 within their frames. |
| 172 | Use 선 for Ibuki's move. |

## Local checks

Rendering all 319 commands with `pieces.render` changed only the seven listed labels. For each image use the upper 2 MiB, read the tile base at command offset +1 and bank at +3, and parse the piece list from the local label index. Compare pixel buffers by ID.

Mednafen 1.0.0 matched 104 T94 captures including 41 Ryu card battle frames, 48 controlled stage frames and restores, 13 menu, story and battle frames and two pause/resume frames. None of these showed the revised captions in normal play. For a separate preview, temporary copies redirected commands 129 and 144 to 131 and 170. These substitutions are absent from the patches. Verify natural placement, timing and icon meanings in further play.

Beetle matched 64 isolated backgrounds and their restores, 180 boot frames and 60 frames after state transfer. All ten input versions produced the same output via IPS and xdelta. Hardware, cartridge saving and direct loading of historical Mednafen snapshots remain unverified.

## T96 normal play verification

T96 uses the unchanged T95 image. Run with emucap and Mednafen 1.0.0 in a fresh output directory.

```sh
python tools/check_card_battle.py T94.ws T95.ws /path/to/emucap-mcp /path/to/mednafen captures
```

The checker launches four independent cold boots. Each folder contains the input log and numbered LCD captures. Capture numbers start at zero. Keeping the input timing matters because changing the wait during dealing can change the hand.

- Ryu 41–55 showed labels 15 and 17 in normal play. Both 16 × 16 boxes matched their ROM pixels and palette on both versions. The only differences were 62 pixels for 이 and 122 for 회.
- Ibuki 55 showed label 170 in the move selector. All 211 changed pixels matched the ink difference for 바람가르기. The surrounding animation and background matched.
- The other 97 paired LCDs were identical. Labels 127, 131, 134 and 172 still need natural placement checks.

### Recovery card experiment

In a separate Mednafen run branch from Ibuki capture 42, wait 400 frames, tap Right, A, Right, then wait 40 frames. Hold each tap for four frames and wait 30 frames after directions, 80 after A and 60 after Start. The second slot shows 회복. Use A, Start, A, A. The +3 cake card gives 3 in the bottom row. From the same selection, move right twice and wait 40 frames before confirming in the same way. The +1 cake gives 1 in that row. The opponent shows 0 in both cases. This confirms 회 as recovery. The initiative interpretation of 이 remains provisional based on the in-game tips and turn order.

The separate review archive includes ten T95 snapshots. Restoring each reproduced its paired LCD. No hardware or cartridge saving checks were performed.

## T97 initiative and move lists

Run the following with Mednafen and emucap 1.0.0 and a new output directory. T95 remains the playable image.

```sh
python tools/check_card_bonus.py T94.ws T95.ws /path/to/emucap-mcp /path/to/mednafen bonus
```

The program boots each version and branches from Ibuki capture 50. Slots count from the left starting at 1. The solo control uses the first card of the matching four-card play. Each pair below gives initiative followed by attack.

| Slots in play order | Solo | Four cards |
| --- | --- | --- |
| 1, 3, 4, 6 | 4, 3 | 6, 7 |
| 3, 4, 6, 1 | 1, 2 | 3, 7 |
| 4, 6, 1, 3 | 3, 1 | 5, 7 |
| 6, 4, 3, 1 | 1, 1 | 3, 7 |

Tip F3_006 names initiative and attack as the two bonuses for four normal cards. The original top icon uses the initial of the term for initiative. The observed top row always rose by two relative to the first card and the middle row always reached seven. Together these support reading 이 as 이니셔티브. This experiment covers one hand. The values were read visually. The checker tests repeated digit shapes for consistency, checks both icons against the ROM, compares all other pixels and restores each result.

### Which labels can appear in the selector?

The upper image contains twelve pointers at F4:BE6F. The selector at F4:BDB1 uses a fighter index and an eight-byte stride. It reads the base heading at record offset 1 and the name at offset 2. These indices select labels starting at 123 and 144 respectively. At F4:BE02 the code can replace a level-one heading with level two or three.

All 76 records matched between T94 and T95 for base heading and name. Their only base headings were 129 and 130. No record used move 172. Ibuki's six slots showed 169, 170, 171, 173, 175 and 174 in that order. The Mednafen SRAM fields at 0xE76 and 0xE6E showed fighter 8 and slots 0 through 5. Locked moves still display their captions.

This rules out finding 127, 131, 134 or 172 by cycling this list. Other UI paths, including the character card prompt after obtaining cards, need separate checks. No hardware or cartridge save tests were performed.
