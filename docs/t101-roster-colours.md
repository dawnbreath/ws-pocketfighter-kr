# T101 · Restore fighter materials on both sides

T101 extends the T99 ROM audited in T100. Its two passes add 2,253 and 841 canonical CTB4 records. No earlier records or Korean strings change. The masks refer to ordered, digest-checked observations in the [T100 routes](t100-roster-audit.md). Repeated tiles vote per pixel. Existing records, very sparse strokes, single-shade sources and tiles shared by multiple sampled actors within a pass are excluded from new proposals. This does not rule out other uses outside the sample. Colour assignments are hand-authored estimates based on the Saturn references.

Card duel previews use team ramps without recognized name tiles. New higher indices previously appeared black. On cached colour changes only, the VBlank hook repeats the two four-entry team ramps across their extra groups for the observed palette signature. No gameplay or text checks were added.

## Local reproduction

Use Python with NumPy and Pillow, NASM, a C compiler and the Beetle WonderSwan revision from T100. Start with the private T99 ROM and a fresh output directory outside git. Set OUT and ROM to absolute paths. The intermediate image is only used to collect the second drawing set. Every capture starts cold. The optional --png switch stores accepted frames privately.

```sh
export PYTHONPATH=tools:tools/mock
bash tools/build_lcd_probe.sh "$OUT/core-build"
d="$OUT/core-build/core"
cc -O2 -shared -fPIC -I"$d/libretro-common/include" tools/roster_probe.c \
  -L"$d" -Wl,-rpath,"$d" -l:mednafen_wswan_libretro.so -o "$OUT/host.so"
probe() { python tools/capture_t101.py "$OUT/host.so" "$@"; }
probe "$ROM" "$OUT/base"
probe "$ROM" "$OUT/old-opponents" --opponent
python tools/rebuild_t101.py "$ROM" "$OUT/base" "$OUT/rc.ws"
probe "$OUT/rc.ws" "$OUT/players"
probe "$OUT/rc.ws" "$OUT/opponents" --opponent
python tools/opponent_t101.py "$OUT/rc.ws" "$OUT/players" "$OUT/opponents" "$OUT/T101.ws"
python tools/check_t101.py "$ROM" "$OUT/T101.ws" "$OUT/base" "$OUT/fixed.csv"
probe "$OUT/T101.ws" "$OUT/new" --png
probe "$OUT/T101.ws" "$OUT/new-opponents" --opponent
python -m unittest discover -s tests -v
```

T101 SHA-256 is `03d5c40b525f6734a99485bc69035167520fdeb90cc1eb10f439f191a7812d24`. Rebuilding twice yielded identical bytes. All 186 tests passed.

## Regression evidence

A row qualifies when at least 300 opaque sprite samples all match the RGB565 LCD. The extra column counts pixels outside the base three shades. Accent also excludes black. A low-colour candidate has some extra pixels but fewer than 10% accent pixels. Exclude the intro rows from the following counts.

| Side | T99 base only / accepted | T101 base only / accepted | T101 low-colour | Same input and source layout | Base-only recoveries in those pairs |
|---|---:|---:|---:|---:|---:|
| P1, 12 fighters | 775 / 11,344 | 0 / 11,324 | 0 | 10,448 | 725 |
| CPU, 4 fighters | 742 / 10,797 | 0 / 10,804 | 11 | 9,282 | 591 |

Match the actor, input, frame and ordered relative tile coordinates, flip flags and 2bpp sources. In particular all 159 previously base-only Felicia battle samples have same-source coloured matches. The separate fixed replay kept 11,309 fully represented T99 battle samples after excluding transfers and clipping. All 749 base-only cases there gained colour. This last check is a table calculation, not an LCD capture.

Mednafen/emucap 1.0.0 matched T99 in all 48 controlled stage captures including restores. The cold route matched in 11 of 13 images. The other two show the same five changed pixels in Ryu's sprite before and after restore. In the Tabasa card route 52 of 56 LCDs matched, with the four changes confined to team-coloured fighters and the move preview. All 26 IPS/xdelta paths reproduced T101. Chromium checked 160 stage-state lookups. The private comparison report contains 42 screenshots.

The CPU sample covers Ken, Ibuki, Chun-Li and Zangief. Different simulation timing can change later inputs' results. Eleven CPU Zangief frames have low accent coverage. Gouki's entrance silhouette remains base-only for 16 samples. Unseen drawings, additional opponents, exact costume boundaries and hardware timing remain open.
