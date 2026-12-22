# T102 · Additional battle inputs and skill cards

Build 809e89b extends T101 at b15bd97. The earlier replay missed base-only poses for every playable character. The new probes restore the same starting state for 18 sequences and sample every third frame for 96 frames per sequence. Names in actions_t102.py describe inputs. They do not establish which moves connected.

The first pass covers 207 distinct observations with less than 10% accent coverage. Replaying both suites on that intermediate ROM revealed six more, including Sakura and Tabasa costume changes. The two passes add 3,295 and 118 CTB4 rows. Existing records remain intact. As in T101, the tool skips shared sources observed across actors within each pass. The masks use hand-estimated material boundaries and the existing palettes. The Saturn arcade entrance also shows a dark silhouette on Gouki, with more visible hair and arm detail. We retained the WS entrance separately from combat.

The first candidate darkened a skill card. CARD_DETAIL now recognizes the detail palette signature in the existing no-HUD VBlank path and repeats the scene shades as in T101. This also restores the Dragon Blow illustration previously affected in T101. Korean strings are unchanged.

## Reproduction

Use the private T101 input as ROM and the host.so build and probe function in [T101](t101-roster-colours.md). Use a fresh OUT directory outside git.

```sh
for side in player opponent
do
  probe "$ROM" "$OUT/base/$side" --actions "--$side"
done
python tools/rebuild_t102.py "$ROM" "$OUT/base/player" "$OUT/base/opponent" "$OUT/pass.ws"
for side in player opponent
do
  probe "$OUT/pass.ws" "$OUT/actions/$side" --actions "--$side"
  probe "$OUT/pass.ws" "$OUT/control/$side" "--$side"
done
python tools/rebuild_t102.py "$OUT/pass.ws" "$OUT/actions/player" "$OUT/actions/opponent" "$OUT/T102.ws" --controls "$OUT/control"
python tools/check_t101.py "$ROM" "$OUT/T102.ws" "$OUT/base/player" "$OUT/fixed.csv"
for side in player opponent
do
  probe "$OUT/T102.ws" "$OUT/new/$side" --actions "--$side" --png
  probe "$OUT/T102.ws" "$OUT/legacy/$side" "--$side"
done
python -m unittest discover -s tests -v
```

T102 SHA-256 is `76ebe6e1104256d61110cabc350ec6efe6a6930a6284cd9524150aa8f0fbde84`. Both builds reproduced the same bytes. All 190 tests passed.

## LCD observations

Only accept samples with at least 300 opaque sprite pixels matching the LCD throughout. Count a sample as base-only if all colours belong to palette slots 1 through 3. Accent excludes black as well as those base shades. Matched pairs share route, input, frame and ordered source tiles with identical coordinates and flips.

| Suite | T101 base-only / accepted | T102 base-only / accepted | Matched pairs | Matched base-only samples restored |
|---|---:|---:|---:|---:|
| Additional P1 | 312 / 6479 | 0 / 6453 | 6054 | 290 |
| Additional CPU | 16 / 6085 | 0 / 6096 | 5334 | 16 |
| Earlier P1 | 0 / 11324 | 0 / 11259 | 10402 | 0 |
| Earlier CPU | 0 / 10804 | 0 / 10667 | 9460 | 0 |

All accepted T102 combat samples reached 10% accent coverage, including the earlier CPU Zangief route. The separate fixed-table calculation restored all 312 base-only P1 observations across 6,479 eligible inputs. Timing changes can expose different drawings on live replay. Repeated poses count multiple times. CPU opponents cover Ken, Ibuki, Chun-Li and Zangief. Gouki retains 16 base-only entrance samples. Unseen moves, precise costume edges and hardware timing remain open.

Against T101, Mednafen/emucap matched 48/48 stage captures including restores, 13/13 cold route images and 55/56 Tabasa card captures. The only change spans 611 pixels in the Dragon Blow illustration at x 85–124, y 49–91. The following card again matches T101. All 28 patches from 14 bases reproduced T102. Chromium verified 176 state lookups, a download and the unknown file path.
