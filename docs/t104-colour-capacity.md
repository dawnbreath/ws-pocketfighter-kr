# T104 · Recover the deferred T103 colours

Build 1bb5736 extends T103 at b4d29ff. The sixteen colour banks and the initial mirror have an unused 2,560-byte gap following the scene tables. T104 moves the 13 palettes to 0x1600, the prefix index to 0x17D0 and the CTB4 table to 0x1800. The builder checks the gap, updates all twelve HUD pointers and rebuilds the existing colour code with adjusted operands. Prior builds keep their original layout. This does not change Korean strings, lookup stride, the number of banks or the ROM size.

Each bank can now hold 1,140 records, up from 1,091. This adds 784 slots overall. Shard 4 now uses 1,117 records and has space for 23 more. The total remaining capacity of 1,785 slots is distributed by source hash. The builder replays the T103 selection against the larger capacity, checks that only the expected 26 records are new, then verifies every old key and output. A future expansion into the gap would require revisiting this layout.

## Local verification

Use the [T103 probes](t103-frame-colours.md) with the T102 dense and contact observations used to build T103. Set ROM to the private T103 image. Use a fresh OUT directory and the host and probe function in [T101](t101-roster-colours.md). The optional copier check uses Unicorn 2.1.4.

```sh
export PYTHONPATH=tools:tools/mock
python tools/rebuild_t104.py "$ROM" "$T102_DENSE" "$T102_CONTACT" "$OUT/T104.ws"
python tools/verify_t104.py "$OUT/T104.ws"
for suite in dense contact legacy
do
  flags=()
  if [ "$suite" != legacy ]; then flags+=("--$suite"); fi
  probe "$ROM" "$OUT/old-$suite" --both "${flags[@]}"
  probe "$OUT/T104.ws" "$OUT/new-$suite" --both "${flags[@]}"
  python tools/audit_t103.py "$OUT/old-$suite" "$OUT/new-$suite" "$OUT/$suite.csv"
  python tools/check_t101.py "$ROM" "$OUT/T104.ws" "$OUT/old-$suite/player" "$OUT/$suite-fixed.csv" --compact-after
done
python -m unittest discover -s tests -v
```

T103 and T104 rebuilt byte for byte. T104 SHA-256 is `318de451496db39b69815da0f21c7903dacec6373c445b7c397da7293377ea81`. All 199 tests passed. The assembled copier returned the expected bytes for 16,455 records and 128 missing tiles across all 16 banks.

| Suite | Accepted T104 | Same source pairs | More accent pixels |
|---|---:|---:|---:|
| Dense P1 | 19377 | 19376 | 605 |
| Dense CPU | 18337 | 18331 | 396 |
| Contact P1 | 8370 | 8369 | 223 |
| Contact CPU | 6964 | 6962 | 234 |
| Legacy P1 | 11259 | 11258 | 244 |
| Legacy CPU | 10662 | 10658 | 257 |

All 26 additions appeared with their expected output bytes in matching observations that gained accent coverage. Changes affected Ryu, Ken, Dan, Gouki, Sakura, Lei-Lei and Tabasa. Of 74,954 matched pairs, 1,959 gained accent pixels and none lost any. Both builds had zero base-only observations in these combat samples. As in T103, repeated poses count separately, entrances are excluded and the four CPU opponents are Ken, Ibuki, Chun-Li and Zangief. This does not establish coverage of every move, precise costume boundaries or hardware timing.

Mednafen/emucap matched T103 on all 48 stage captures including restores, 13 cold-route images and 56 card screens. All 32 IPS and xdelta paths from 16 bases produced identical output. Chromium verified 208 snapshot lookups, download contents, the unknown-file path and comparison controls.
