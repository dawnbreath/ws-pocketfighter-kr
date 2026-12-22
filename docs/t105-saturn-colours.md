# T105 · Saturn-guided colours for all twelve fighters

T105 extends T104 (`318de451…`). Every fighter was compared by eye with the Saturn version and recoloured. T105 SHA-256 is `15a336e0159f625340faa2b260384d84dad643d8b84f4d5bd6431d26bf408eed`.

T104 coloured many tiles one at a time, so a sleeve or a head could change material between frames. T105 labels materials on key poses with polygons (`data/palettes/t105.json`), spreads those labels to all captured poses, then votes once per source tile. Each fighter now has its own HUD selector, so tiles shared by two fighters, cards or menus no longer force one colour on all of them. Only the colour tables, the twelve palettes, the unused selector byte and the header checksum changed. Code, text, stages and 2bpp graphics are the same as in T104.

## Per fighter

| Fighter | Saturn reference | T104 | T105 | Still open |
|---|---|---|---|---|
| Ryu | White gi, dark red-brown hair, red gloves | Lilac gi, hair switching between brown and black | White gi with blue-grey shade, one hair colour, red gloves | Belt too large in some punches |
| Ken | Red gi, blond, tan gloves | Whole gi flashed to skin while walking and when hit | Red gi in every reviewed common pose | Glove turns red in one high kick; gloves darker than Saturn |
| Chun-Li | Blue dress with gold trim, white buns, brown tights | Black wrist patches, white boots | Blue boots, gold trim, brown spiked bracelets | Poses 38, 39, 41, 44 |
| Sakura | White top, navy skirt, brown hair, white headband | Headband tails skin-coloured, grey-blue skirt | White tails, navy skirt, dark brown hair | Scooter and costume poses 39–47 |
| Morrigan | Green hair, black leotard and wings, mauve tights | Hair and legs turned skin-coloured while walking, orange wings | Green hair, charcoal leotard and wings, mauve tights | Skin-coloured wings in some kicks (38, 43) |
| Lei-Lei | Magenta hat and dress, gold trim, purple hair | Dress turned navy or black when moving | Magenta and gold in all reviewed common poses | None noted |
| Felicia | Light blue hair, white fur, pink inner ear | Dark blue hair, blue patches on fur | Light blue hair with strands, white fur, pink ear | Brown edge in the spin (37, 38) |
| Tabasa | Purple hat and cape, red hair, grey robe | Blond hair, maroon cape, black boots | Red hair, purple cape, grey robe | Rare attacks 28, 30, 33, 37, 40–45 |
| Ibuki | Tan hair, navy mask, ochre top, grey trousers | Beige all over, black block for a belt | Four separate materials | Rare poses 21, 22, 27, 29, 34, 36, 37, 39, 42, 43 |
| Zangief | Brown hair and beard, red trunks, gold trim | Orange-brown hair, no gold | Dark brown hair, gold trim | Yellow specks on some trunks; wristband missing in some walks |
| Dan | Pink gi, dark brown gloves | Gi switched between pink and magenta | One pink, dark brown gloves | Skin-coloured chest in 9, 10, 13 |
| Gouki | Red hair, red-brown skin, dark grey gi | Olive-brown skin, blue-grey gi | Red-brown skin, grey gi | None noted |

Pose numbers are the frequency order from `load_poses`. The first 48 poses per fighter, at least 88% of captured frames, were reviewed by eye.

## Known limits

- **Slightly slower.** Lookups run about 2.4% more instructions per tile. Over 2,100 idle frames after an identical start, T105 ended 0–14 frames behind T104 (0–0.7%, median 4.5). It is measured in the emulator, not on hardware. As a result equal frame numbers do not always show equal poses.
- 375 low-impact rows did not fit and show plain skin slots.
- Card duels use red and blue team ramps. 341 of 8,058 observed duel tiles still use a slot whose brightness differs from the source (239 in T104).
- The CPU side was seen only with Ken, Ibuki, Chun-Li and Zangief.
- The Mednafen/emucap harness was not available here. Checks used the repository's Beetle WonderSwan (Mednafen-derived) probe instead, so the official harness run is still needed.

## Reproduce

`D4`, `K4` and `L4` are private T104 captures (`--both` with `--dense`, `--contact` and neither).

```sh
export PYTHONPATH=tools:tools/mock OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python tools/pose_colours.py "$OUT/colours.csv" "$D4" "$K4" "$L4"
seq 0 11 | xargs -P4 -I{} python tools/ui_tiles_t105.py "$HOST" "$T104" "$OUT/ui{}.csv" {}
python tools/rebuild_t105.py "$T104" "$OUT/colours.csv" "$OUT/T105.ws" "$OUT"/ui*.csv
python tools/verify_t104.py "$OUT/T105.ws"
```

The CSV files contain source tiles. Keep them out of git. Pass `--t105` to `capture_t101.py` when capturing this build.

## Verification

- Copier: 18,238 records and 127 misses across 16 banks returned the expected bytes.
- All 2,534 observed menu, card and effect tiles keep their T104 fallback output.
- 56 card-battle shots per route: remaining differences from T104 are timing or fighter colours. The card frames sampled match a T104 frame exactly at an offset of 1–30 frames.
- 12 routes of menus, cards and attract mode were compared; mismatched frames were sampled by eye and showed fades, timing or different random choices, not colour leaks.
- `audit_t103.py` against T104. Pairs with fewer accent pixels are expected here, because materials moved between slots; this count does not measure visual quality.

| Suite | Accepted T104 | Accepted T105 | Base-only T105 | Same source pairs | More accent | Fewer accent |
|---|---:|---:|---:|---:|---:|---:|
| Dense P1 | 19377 | 19410 | 0 | 17630 | 14806 | 2785 |
| Dense CPU | 18337 | 18607 | 1 | 11059 | 10076 | 983 |
| Contact P1 | 8370 | 8700 | 13 | 6608 | 5542 | 1052 |
| Contact CPU | 6964 | 7870 | 0 | 4340 | 3856 | 484 |
| Legacy P1 | 11259 | 11390 | 0 | 8902 | 7591 | 1301 |
| Legacy CPU | 10662 | 10938 | 0 | 6421 | 6066 | 355 |

- Tests: 207 of 210 pass. The three `test_lint_ko` cases need `fonts/Galmuri11.ttf`, which is not in the repository.
