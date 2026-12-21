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
