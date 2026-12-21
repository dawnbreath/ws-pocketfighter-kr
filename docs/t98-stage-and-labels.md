# T98 stage colours and Tabasa's card captions

T98 builds on the playable T95 image. T96 and T97 added verification and retained that image. Use the private Saturn MODE1/2352 track 01 and Galmuri14.ttf. The builder checks both input hashes and the final image.

```sh
python tools/rebuild_t98.py T95.ws track.bin review --lcd-probe "$WS_LCD_PROBE"
python tools/check_tabasa.py T95.ws review/T98.ws /path/to/emucap-mcp /path/to/mednafen captures
PYTHONPATH=tools:tools/mock python -m unittest discover -s tests -v
python scripts/lint_ko.py --master text/master.json
```

| File | SHA-256 |
| --- | --- |
| T95 | 418e968ed9035d2a2389dbcd86f5a81950babab84f90f2c5d40ed626fdbc2c50 |
| Galmuri14.ttf | d3818c0f2898a3b2d79ccd04ec1e4de5e8940aa26abee261f73e315a44ce8df9 |
| T98 | 25b1e94441458bd2915ab5370d24a59f207afdc0a4709a96328bb77a9db76d21 |

## Korean graphics

The original layout skips one 8 × 8 cell in the lower half of each affected name. Korean strokes extend into that cell. T98 moves a blank lower-left piece to cover it, preserving the rendered margins, piece count, terminators and shared tiles. It uses four free F1 tiles starting at F1:FCFB. The builder checks the entire ink mask against Galmuri14.

| Label | Caption | Ink pixels restored |
| --- | --- | ---: |
| 208 | 레버리 소드 | 12 |
| 209 | 드래곤즈 로어 | 15 |
| 211 | 언터처블 포스 | 10 |
| 212 | 드래곤 아포칼립스 | 4 |

All 319 labels were compared. Only these four changed. Mednafen 1.0.0 cold boots reached all six Tabasa captions with no injected commands. The LCD changes matched the restored ink masks exactly. Labels 207 and 210 matched T95. Seeing a locked caption does not verify using the move.

## Stage fitting

T93 tries single row changes when a pattern has more than three users. T98 also searches simultaneous changes, visiting the most constrained users first. A per-pixel minimum over the remaining palette choices bounds the best possible error. The search keeps the earlier solution as a fallback and limits each pattern to 2,000 visits. Optimality is not guaranteed. Single-use tiles can use the same eight rows. The T94 ramp pass follows the search. No gameplay hooks, map dimensions or tile budgets changed.

| Stage | Improved pixels |
| --- | ---: |
| ST00 | 215 |
| ST01 | 320 |
| ST02 | 181 |
| ST03 | 230 |
| ST04 | 117 |
| ST05 | 165 |
| ST06 | 250 |
| ST07 | 78 |

Across 157 registered reference regions, 1,556 of 250,378 pixels in 85 cells moved closer to the Saturn reference. None moved further away. The weighted mean absolute channel error fell from 13.692 to 13.604. The comparison covers the registered regions at normal brightness. All 16 light levels on each stage retained the other pixels. Both brightness endpoints matched T95.

Beetle matched the expected changes on 64 isolated frames and restores. The 180 cold boot and 60 transferred frames matched. Mednafen comparisons covered 48 controlled stage pairs with restores. At frame 120 the top eight lines use scroll Y 12 before switching to 14. Checking that split resolved the static checker mismatch on all eight stages. No changed pixels fell outside the expected stage masks. Five pre-fight captures, four normal fight captures with restores and pause/resume were identical.

The private ZIP includes the comparison page from `tools/t98_compare.html`, paired LCDs, change masks, six Tabasa states and 16 stage states. Its guide matched 128 published stage snapshots. All 22 IPS/xdelta routes reproduced T98. Hardware, cartridge saves, direct compatibility with old snapshots and full natural progression remain unverified.

## Other card labels

F4:E5BE resolves a table via F1:3680 using DL and a label within it using DH. The observed direct DL=1 sites at F4:B097, B38D, B39D, B3AD and BE30 cover hand types, confirmation choices and move headings. The DH=11 decimal value at F4:D18E uses DL=5, so it does not establish a character card display. The four remaining IDs 127, 131, 134 and 172 still need separate display evidence. This inspection does not prove they are unused.
