# T105 · Saturn-guided colours for all twelve fighters

T105 extends T104 (`318de451…`). Every fighter was compared by eye with the Saturn version and recoloured. The current build is revision 2, SHA-256 `8b48e698fc15a79fc24fc7218e65e8af5c6a822f5ae2d9b0aa31c17c63b8452e`. The first build was `15a336e0…`.

T104 coloured many tiles one at a time, so a sleeve or a head could change material between frames. T105 labels materials on key poses with polygons (`data/palettes/t105.json`), spreads those labels to all captured poses, then votes once per source tile. Each fighter now has its own HUD selector, so tiles shared by two fighters, cards or menus no longer force one colour on all of them. Only the colour tables, the twelve palettes, the unused selector byte and the header checksum changed. Code, text, stages and 2bpp graphics are the same as in T104.

## Revision 2

Review of the first build found patches of the wrong colour even while standing, worse in motion, a dark block on Morrigan's and Felicia's chest, a flat Ibuki, red bleeding between Zangief's legs, and gloves or clothes merging with skin. The first review had used small sheets and missed this flicker.

- Standing and walking poses are now aligned to fully painted templates (`templates` in `t105.json`), so a belt, glove or sleeve keeps its colour between frames. Those poses then teach the other moves.
- Cloth pixels that touch light skin are darkened to an outline.
- Morrigan's neckline and Felicia's midriff use a soft skin shade instead of the dark one.
- Ibuki gained a mask, belt and lighter thigh material. Zangief's trunks have their own red and his thighs are skin.
- Ken's gloves moved to orange-brown. The darkest glove shade of Ryu and Dan is lighter.

## Per fighter

| Fighter | Saturn reference | T104 | T105 | Still open |
|---|---|---|---|---|
| Ryu | White gi, dark red-brown hair, red gloves | Lilac gi, hair switching between brown and black | White gi closed at the shoulders, stable belt, red gloves | Bare chest too large in poses 18, 29, 31; belt too large in 17 |
| Ken | Red gi, blond, tan gloves | Whole gi flashed to skin while walking and when hit | Red gi, orange-brown gloves separate from skin | Shoulders partly blond or brown in 25, 28 |
| Chun-Li | Blue dress with gold trim, white buns, brown tights | Black wrist patches, white boots | Blue dress and boots, gold trim, brown spiked bracelets | Dress colour incomplete in 12, 31, 34 |
| Sakura | White top, navy skirt, brown hair, white headband | Headband tails skin-coloured, grey-blue skirt | White top, navy skirt, red gloves | Headband tail partly skin-coloured in 21, 23, 25; legs in 28, 33; costume poses 39–47 |
| Morrigan | Green hair, black leotard and wings, mauve tights | Hair and legs turned skin-coloured while walking, orange wings | Skin neckline, charcoal leotard edge, mauve tights | Neckline is only a few pixels high; wings in 38, 43 not rechecked |
| Lei-Lei | Magenta hat and dress, gold trim, purple hair | Dress turned navy or black when moving | Magenta and gold in standing and walking poses | Gold on the claws in 35 |
| Felicia | Light blue hair, white fur, pink inner ear | Dark blue hair, blue patches on fur | White fur, skin midriff | Midriff is a flat patch in some standing frames; arm colours in 24, 33, 34 |
| Tabasa | Purple hat and cape, red hair, grey robe | Blond hair, maroon cape, black boots | Red hair, purple cape, grey robe | Transformations 17, 18, 28, 30 and rare attacks after 30 |
| Ibuki | Tan hair, navy mask, ochre top, grey trousers | Beige all over, black block for a belt | Mask, ochre top, belt, grey trousers with lighter thighs, ochre ankles | Belt hard to see at original size; poses 21, 22, 27, 29, 34 |
| Zangief | Brown hair and beard, red trunks, gold trim | Orange-brown hair, no gold | Red only on the trunks, brown beard, red and gold wristbands | Gold too large in 22, 28, 29; trunks broken up in 15 |
| Dan | Pink gi, dark brown gloves | Gi switched between pink and magenta | Pink gi, black belt, dark brown gloves | Skin-coloured chest in 3, 18, 25, 28, 29 |
| Gouki | Red hair, red-brown skin, dark grey gi | Olive-brown skin, blue-grey gi | Gi covers the chest in standing and walking poses, brown gloves | Forearm partly grey in 15, 28; bare chest in 19, 26 |

Pose numbers are the frequency order from `load_poses`. For revision 2, about the first 36 poses per fighter were reviewed by eye, plus LCD captures of idle, walk, punch, kick and jump. Rarer poses were seen only in the first build.

## Known limits

- **Slightly slower.** Lookups run about 2.4% more instructions per tile. Over 2,100 idle frames after an identical start, four of the twelve routes ended 1–13 frames behind T104 (up to 0.6%). The first build was measured on all twelve and ended 0–14 frames behind. It is measured in the emulator, not on hardware. As a result equal frame numbers do not always show equal poses.
- 538 low-impact rows did not fit and show plain skin slots. Together with other mismatches this affects at most 0.03% of the captured pixels of any fighter.
- Card duels use red and blue team ramps. 1,382 of 8,058 observed duel tiles still use a slot whose brightness differs from the source (239 in T104, 341 in the first build), because the new outlines take the space reserved for them. The duel fights sampled still read clearly.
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

- Copier: 18,240 records and 127 misses across 16 banks returned the expected bytes.
- All 2,534 observed menu, card and effect tiles keep their T104 fallback output.
- 56 card-battle shots per route: remaining differences from T104 are timing or fighter colours. The card frames sampled match a T104 frame exactly at an offset of 1–30 frames.
- First build only: 12 routes of menus, cards and attract mode were compared; mismatched frames were sampled by eye and showed fades, timing or different random choices, not colour leaks.
- `audit_t103.py` against T104. Pairs with fewer accent pixels are expected here, because materials moved between slots; this count does not measure visual quality. The dense and contact rows below are from the first build; the legacy rows are from revision 2.

| Suite | Accepted T104 | Accepted T105 | Base-only T105 | Same source pairs | More accent | Fewer accent |
|---|---:|---:|---:|---:|---:|---:|
| Dense P1 | 19377 | 19410 | 0 | 17630 | 14806 | 2785 |
| Dense CPU | 18337 | 18607 | 1 | 11059 | 10076 | 983 |
| Contact P1 | 8370 | 8700 | 13 | 6608 | 5542 | 1052 |
| Contact CPU | 6964 | 7870 | 0 | 4340 | 3856 | 484 |
| Legacy P1 | 11259 | 11463 | 0 | 8865 | 8144 | 685 |
| Legacy CPU | 10662 | 10958 | 0 | 6460 | 5843 | 259 |

- Tests: 209 of 212 pass. The three `test_lint_ko` cases need `fonts/Galmuri11.ttf`, which is not in the repository.
