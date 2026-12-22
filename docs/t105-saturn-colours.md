# T105 · Saturn-guided colours for all twelve fighters

T105 extends T104 (`318de451…`). Every fighter was compared by eye with the Saturn version and recoloured. The current build is revision 3, SHA-256 `3bef0d4b277adb1310f3bd6d9d3c6fe986a20f80cb7c0cf582fdd656f775e749`. Revision 2 was `8b48e698…` and the first build was `15a336e0…`.

T104 coloured many tiles one at a time, so a sleeve or a head could change material between frames. T105 labels materials on key poses with polygons (`data/palettes/t105.json`), spreads those labels to all captured poses, then votes once per source tile. Each fighter now has its own HUD selector, so tiles shared by two fighters, cards or menus no longer force one colour on all of them. Only the colour tables, the twelve palettes, the unused selector byte and the header checksum changed. Code, text, stages and 2bpp graphics are the same as in T104.

## Revision 2

Review of the first build found patches of the wrong colour even while standing, worse in motion, a dark block on Morrigan's and Felicia's chest, a flat Ibuki, red bleeding between Zangief's legs, and gloves or clothes merging with skin. The first review had used small sheets and missed this flicker.

- Standing and walking poses are now aligned to fully painted templates (`templates` in `t105.json`), so a belt, glove or sleeve keeps its colour between frames. Those poses then teach the other moves.
- Cloth pixels that touch light skin are darkened to an outline.
- Morrigan's neckline and Felicia's midriff use a soft skin shade instead of the dark one.
- Ibuki gained a mask, belt and lighter thigh material. Zangief's trunks have their own red and his thighs are skin.
- Ken's gloves moved to orange-brown. The darkest glove shade of Ryu and Dan is lighter.

## Revision 3

Review of revision 2 found that attack poses still smeared: bare chests on Ryu and Dan, claws and sleeves of one colour on Lei-Lei, trousers and top merged on Ibuki, skin-coloured wings on Morrigan.

- 177 attack poses were corrected by hand (`attacks` in `t105.json`). They are painted over the spread labels, then spread once more so that rarer moves learn from them.
- Standing and walking templates did not change.
- Poses 0–63 of each fighter were reviewed by eye, where that many exist.

## Per fighter

| Fighter | Saturn reference | T104 | T105 | Still open |
|---|---|---|---|---|
| Ryu | White gi, dark red-brown hair, red gloves | Lilac gi, hair switching between brown and black | White gi closed at the shoulders, stable belt, red gloves | Sleeves partly skin in 42, 43, 49, 56; headband tail white in 52, 53, 62 |
| Ken | Red gi, blond, tan gloves | Whole gi flashed to skin while walking and when hit | Red gi, orange-brown gloves separate from skin | Gloves red in the falling poses 39, 40, 52, 60, 62; toes red in 42 |
| Chun-Li | Blue dress with gold trim, white buns, brown tights | Black wrist patches, white boots | Blue dress and boots, gold trim, brown spiked bracelets | Blue face behind the ball in 50, 60; legs in 39, 53, 54 |
| Sakura | White top, navy skirt, brown hair, white headband | Headband tails skin-coloured, grey-blue skirt | White top, navy skirt, red gloves | Scooter skin-coloured in 42, 46; headband tail partly blue in 43, 51, 53; hair edge blue in some costume poses |
| Morrigan | Green hair, black leotard and wings, mauve tights | Hair and legs turned skin-coloured while walking, orange wings | Skin neckline, charcoal leotard edge, mauve tights | Neckline is only a few pixels high; wing or tail tips skin-coloured in 44, 46, 59; hair patch on the thigh in 36 |
| Lei-Lei | Magenta hat and dress, gold trim, purple hair | Dress turned navy or black when moving | Magenta and gold in standing and walking poses | Claws partly gold in 48, 50; trouser leg grey in 41, 61; collar purple in several poses |
| Felicia | Light blue hair, white fur, pink inner ear | Dark blue hair, blue patches on fur | White fur, skin midriff | Midriff is a flat patch in some standing frames; blue patches on fur in 40, 47, 48, 51, 55; tail tip brown in some poses |
| Tabasa | Purple hat and cape, red hair, grey robe | Blond hair, maroon cape, black boots | Red hair, purple cape, grey robe | Hat tip skin-coloured in several poses; cat in 39 has skin colours; robe and legs merge in 46 |
| Ibuki | Tan hair, navy mask, ochre top, grey trousers | Beige all over, black block for a belt | Mask, ochre top, belt, grey trousers with lighter thighs, ochre ankles | Belt hard to see at original size; robe is one flat colour in 36, 39, 50; no ochre top in 42, 53, 61; hands ochre in 16, 49, 59, 63 |
| Zangief | Brown hair and beard, red trunks, gold trim | Orange-brown hair, no gold | Red only on the trunks, brown beard, red and gold wristbands | Trunks broken up in 50, 52–55, where throws mix two fighters |
| Dan | Pink gi, dark brown gloves | Gi switched between pink and magenta | Pink gi, black belt, dark brown gloves | Gloves pink in 53; gloves and feet share brown in 42, 54 |
| Gouki | Red hair, red-brown skin, dark grey gi | Olive-brown skin, blue-grey gi | Gi covers the chest in standing and walking poses, brown gloves | Bare brown chest in 37, 38, 47, 48; hair colour on the shoulder in 42, 62 |

Pose numbers are the frequency order from `load_poses`. Poses after 63 were not reviewed. LCD captures of idle, walk, punch, kick, sweep, launch, air and close attacks were also viewed.

## Known limits

- **Slightly slower.** Lookups run about 2.4% more instructions per tile. Over 2,100 idle frames after an identical start, four of the twelve routes ended 3–13 frames behind T104 (up to 0.6%). The first build was measured on all twelve and ended 0–14 frames behind. It is measured in the emulator, not on hardware. As a result equal frame numbers do not always show equal poses.
- 622 low-impact rows did not fit and show plain skin slots (538 in revision 2). Weighted by how often each captured tile appears, 0.04–0.23% of a fighter's pixels differ from the intended colour; revision 2 gives 0.02–0.21% with the same measurement. The 0.03% stated for revision 2 came from a narrower measurement.
- Card duels use red and blue team ramps. 1,473 of 8,058 observed duel tiles still use a slot whose brightness differs from the source (239 in T104, 341 in the first build, 1,382 in revision 2), because the new outlines take the space reserved for them. The duel fights sampled still read clearly.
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
- `audit_t103.py` against T104. Pairs with fewer accent pixels are expected here, because materials moved between slots; this count does not measure visual quality. The dense and contact rows below are from the first build; the legacy rows are from revision 3.

| Suite | Accepted T104 | Accepted T105 | Base-only T105 | Same source pairs | More accent | Fewer accent |
|---|---:|---:|---:|---:|---:|---:|
| Dense P1 | 19377 | 19410 | 0 | 17630 | 14806 | 2785 |
| Dense CPU | 18337 | 18607 | 1 | 11059 | 10076 | 983 |
| Contact P1 | 8370 | 8700 | 13 | 6608 | 5542 | 1052 |
| Contact CPU | 6964 | 7870 | 0 | 4340 | 3856 | 484 |
| Legacy P1 | 11259 | 11386 | 0 | 9118 | 8454 | 589 |
| Legacy CPU | 10662 | 10857 | 0 | 6972 | 6259 | 328 |

- Tests: 210 of 213 pass. The three `test_lint_ko` cases need `fonts/Galmuri11.ttf`, which is not in the repository.
