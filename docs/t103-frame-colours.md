# T103 · Short battle poses and shared gi panels

Build 734af77 extends T102 at 9e9eedd. The 18 action paths now support frame-by-frame recording. Sampling every third row from those T102 runs reproduced all 6,912 previous observations per side, including exclusions. Four accepted P1 Ibuki frames between those checks had only the base shades. Eight more paths following a 44-frame approach revealed additional gaps. The host can now inspect both sides of a single LCD snapshot.

The new masks target drawings with less than 25% of opaque pixels outside the base ramp and black. The threshold for Zangief is 10% because much of his body is uncovered. Skip a torn Ken transfer. A separate set of 39 hand-marked regions assigns material 1 to gi panels shared exclusively among Ryu, Ken, Dan and Gouki in these observations. This lets the same source use white, red, pink or dark blue respectively. Ryu's ra frame 4 went from 133 to 285 accent pixels. The original base-only test missed his skin-coloured trousers.

There are 967 new CTB4 records, including 110 shared panels. No prior records, hooks, strings or palette entries changed. Shard 4 reached its record limit. To stay in bounds the builder defers 26 candidates, preferring drawings below 10% and then larger coloured areas. Future work should examine table capacity before adding more poses. The sample does not establish all uses of a tile.

## Reproduction

Use the [T101 host build](t101-roster-colours.md), the private T102 ROM and a fresh output directory outside git. Run from the repository root with OUT, ROM and the probe shell function set as in T101. The optional --png flag keeps LCD images locally. The optional --half=0 and --half=1 filters split the roster across two processes writing separate actor folders.

```sh
export PYTHONPATH=tools:tools/mock
probe "$ROM" "$OUT/dense" --dense --both
probe "$ROM" "$OUT/contact" --contact --both
probe "$ROM" "$OUT/legacy" --both
python tools/rebuild_t103.py "$ROM" "$OUT/dense" "$OUT/contact" "$OUT/T103.ws"
probe "$OUT/T103.ws" "$OUT/new-dense" --dense --both
probe "$OUT/T103.ws" "$OUT/new-contact" --contact --both
probe "$OUT/T103.ws" "$OUT/new-legacy" --both
for suite in dense contact legacy
do
  python tools/audit_t103.py "$OUT/$suite" "$OUT/new-$suite" "$OUT/$suite.csv"
done
for suite in dense contact
do
  python tools/check_t101.py "$ROM" "$OUT/T103.ws" "$OUT/$suite/player" "$OUT/$suite-fixed.csv"
done
python -m unittest discover -s tests -v
```

T103 SHA-256 is `49e4a5addeeaa7cf0a58a0f1d8d6d7cd6806146741c0fbaefe8497208fcf6634`. The rebuild matched byte for byte. All 195 tests passed.

## Results

Each battle observation must match the LCD on at least 300 opaque pixels with no disagreement. The weak count includes all observations with less than 10% accent coverage. Pairs must match input, frame, source tile positions, flips, source bytes and opaque count. The legacy suite excludes entrances.

| Suite | T102 base / accepted | T103 base / accepted | Matched | Base restored | More accent |
|---|---:|---:|---:|---:|---:|
| Dense P1 | 4 / 19381 | 0 / 19377 | 19096 | 4 | 2021 |
| Dense CPU | 0 / 18340 | 0 / 18337 | 18180 | 0 | 1238 |
| Contact P1 | 161 / 8375 | 0 / 8370 | 8250 | 154 | 1030 |
| Contact CPU | 20 / 6966 | 0 / 6964 | 6901 | 19 | 615 |
| Legacy P1 | 0 / 11259 | 0 / 11259 | 11114 | 0 | 901 |
| Legacy CPU | 0 / 10667 | 0 / 10662 | 10579 | 0 | 810 |

No matched pair lost accent pixels. There were no weak T103 battle observations. Eight T102 base-only cases did not match a T103 source layout. On the separate fixed P1 calculation all 165 base-only samples gained colour across 19,378 dense and 8,373 contact observations. Repeating the contact and legacy runs with the two half-roster processes produced identical CSV files.

Mednafen/emucap matched T102 pixel for pixel across all 48 stage images including restores, 13 cold route images and 56 card screens. All 30 patches from 15 bases reconstructed T103. Chromium verified 192 state lookups, download contents, unknown-file handling and the interactive comparison view. The eight-page private report has 42 screenshots.

Samples include repeated poses. CPU coverage is limited to Ken, Ibuki, Chun-Li and Zangief. Costume boundaries, other opponents, uncovered moves, entrances and hardware timing require further review. Saturn captures are colour references only.
