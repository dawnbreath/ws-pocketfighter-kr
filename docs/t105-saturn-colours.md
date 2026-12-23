# T105 · Saturn-guided colours for all twelve fighters

T105 extends T104 (`318de451…`). Every fighter was compared by eye with the Saturn version and recoloured. The current build is revision 8, SHA-256 `9f43424139009b50a48e989c42f4b300c4d585c59df644b9938efa50ac3f7a7b`. Revision 7 was `4bd4e058…`, revision 6 was `ad4dbcfd…`, revision 5 was `cacc191a…`, revision 4 was `f4be4878…`, revision 3 was `3bef0d4b…`, revision 2 was `8b48e698…` and the first build was `15a336e0…`.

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

## Revision 4

Review of revision 3 found that fists and gloves could not be told apart, Zangief's trunks ran into the crotch, Gouki's beads, skin and gi were smeared, and costume details differed from the Saturn version on most fighters. Each fighter's standing pose was compared with the Saturn picture part by part.

- Gloves are now only the wrist band; fingers are skin. Ryu, Dan and Gouki use an automatic rule (`glove`), and other poses are set by hand (`hands`).
- Zangief's red stops at the trunks. The gap between the legs is skin or its shadow.
- New materials: Gouki's prayer beads, Sakura's yellow scarf and Tabasa's brown sash. They share existing palette slots.
- Sakura has a thin headband, white sleeves and toe caps. Lei-Lei has gold cuffs with a dark lining. Chun-Li has white boots and lighter tights.
- Ibuki's knees are bare skin. Her torso is grey where her arms are away from it, and ochre only where the arm guards cross it.
- Dan's and Ibuki's heads were painted dot by dot and copied to every pose that shows the same drawing (`stamps`). Dan has black brows, a skin ear and brown hair; Ibuki has dark eyes, a black hair strand and a grey-brown shaded hood.
- `O>V` edits repaint one material only, so nearby skin is not touched. 297 poses now have hand corrections, in addition to 37 templates.

## Revision 5

Review of revision 4 found smeared chins, gi fronts, bare chests between clothes and Lei-Lei's eyes. Each was repainted dot by dot against the Saturn version.

- Ryu, Ken and Dan: the open V of the chest is skin, the lapel and shoulder are gi. Dan's Saturn picture shows no open chest; the V follows the WonderSwan drawing. Ken has black eyes.
- Lei-Lei: black pupils, white highlights, blue lower irises and a pink cheek. Her hair is a lighter purple so the eyes stand out.
- Morrigan and Felicia: the chin line and the lines on the chest are drawn again. Morrigan's bodice has two separate cups with skin between them.
- Sakura and Chun-Li: the chin and neck no longer take the collar colour. Tabasa's collar is robe, not hair.
- Ibuki: standing and crouching torso is grey, with ochre only on the belt and arm guards. This separates her arms from her body.
- Gouki: beads and gloves are separate when he crouches.
- `stamps` is now a list, so one pose can supply several parts (35 parts). 311 poses have hand corrections.
- Ken blinks in his idle animation; those frames have closed eyes in the original drawing.

## Revision 6

Review of revision 5 found the chins and gi fronts of Dan, Gouki, Ken and Ryu still wrong. One or two dots of the right cheek were painted as gi, and the lapel below the chin was painted as skin.

- Ryu and Ken: skin now ends exactly on the jaw line. The lapel runs from the right shoulder to the belly in gi colour, as in the Saturn version. This replaces the open skin V of revision 5.
- Dan: the chest is pink directly below the chin, as in the Saturn version.
- Gouki: beads are dark red-brown instead of bright orange, so the chin stands out. His ear no longer has gi-coloured dots, and his brow is black.
- Ryu has black eyes and maroon hair. Ken keeps black eyes in seven more attack and landing poses.
- `stamps` holds 61 parts, and 330 poses have hand corrections. The most frequent 35–45 poses of these four fighters were viewed.

## Revision 7

Review of revision 6 found the gi vanishing while Ryu walks, and the chins of Gouki and Dan still wrong. Scaling the Saturn faces to the WonderSwan size showed that revision 6 had misread both chins.

- Ryu: two frames of the forward walk and four of the backward walk lost the lapel or part of it to skin. All now have the same lapel as their neighbours. The headband tail stays red in those frames.
- Gouki: the dark line below the eye is his mouth, and the light patch under it is his chin. Revision 6 had painted that patch as beads. The beads are now to the left of the chin and in a thin row below it.
- Dan: the three rows below the mouth are his chin, with the jaw line as outline. The gi starts below them. Crouching no longer has pink knuckles.
- 376 poses have hand corrections. All captured idle, walk, crouch and jump frames of the three fighters were viewed from the built ROM.
- Ryu's eyes are still brown in three of the five jump poses.

## Revision 8

Review of revision 7 found the area between the face and the arms smeared on every fighter, with skin and clothes hard to tell apart. The Saturn standing pose of each fighter was scaled and aligned to the WonderSwan drawing on the same dot grid. That showed which dots are sleeve, collar, wrist guard or finger.

- Skin outline: the dark brown shade was as dark as clothing and gloves. It is now a lighter brown (mauve on Morrigan, as in the Saturn version). Gouki keeps his.
- Ryu, Ken, Dan, Gouki: the shoulder of the gi above the raised fist was skin, hair or glove colour. It is now cloth in the captured standing and walking frames where it is visible. Gouki's raised fist hides it in some standing frames.
- Chun-Li: the bracelet between chin and fist is brown with white studs instead of blue or skin.
- Sakura: the hand under the chin is skin with a red wrist glove; it was shirt white. The scarf is yellow.
- Tabasa: the hand under the chin and the inner forearm are skin; they were robe grey.
- Ibuki: the forearm across the chest has its ochre guard; it was part of the grey top.
- Zangief: the lower beard and chest hair are brown; they were skin shade.
- Morrigan: hair, boots and dust no longer turn skin or pink while she walks backward.
- Lei-Lei: the talisman is yellow in all reviewed moves, and the hat edge is gold while standing.
- Eyes: Felicia green and black, Morrigan black, Chun-Li and Sakura dark brown in standing and walking poses.
- 398 poses have hand corrections and `stamps` holds 128 parts. All captured idle and walk frames of the twelve fighters were viewed from the built ROM, with crouch, jump and punch at a smaller size.
- Attack and jump poses did not get the same dot-by-dot treatment. Eyes are still skin brown in several of them.

## Per fighter

| Fighter | Saturn reference | T104 | T105 | Still open |
|---|---|---|---|---|
| Ryu | White gi, dark red-brown hair, red gloves | Lilac gi, hair switching between brown and black | White gi, stable belt, red wrist gloves with skin fingers | Sleeves partly skin in 42, 43, 49, 56; headband tail white in 52, 53, 62 |
| Ken | Red gi, blond, tan gloves | Whole gi flashed to skin while walking and when hit | Red gi, orange-brown wrist gloves with skin fingers | Gloves red in the falling poses 39, 40, 52, 60, 62; toes red in 42 |
| Chun-Li | Blue dress with gold trim, white buns, brown tights | Black wrist patches, white boots | Blue dress, white boots, gold trim, brown spiked bracelets | Blue face behind the ball in 50, 60; legs in 39, 53, 54 |
| Sakura | White top, navy skirt, brown hair, white headband | Headband tails skin-coloured, grey-blue skirt | White sleeves, navy collar and skirt, yellow scarf, thin headband, red gloves | Scooter skin-coloured in 42, 46; headband tail partly blue in 43, 51, 53; hair edge blue in some costume poses |
| Morrigan | Green hair, black leotard and wings, mauve tights | Hair and legs turned skin-coloured while walking, orange wings | Skin neckline, charcoal leotard edge, mauve tights | Neckline is only a few pixels high; wing or tail tips skin-coloured in 44, 46, 59; hair patch on the thigh in 36 |
| Lei-Lei | Magenta hat and dress, gold trim, purple hair | Dress turned navy or black when moving | Magenta and gold, gold cuffs behind white claws | Claws partly gold in 48, 50; trouser leg grey in 41, 61; collar purple in several poses |
| Felicia | Light blue hair, white fur, pink inner ear | Dark blue hair, blue patches on fur | White fur, skin midriff | blue patches on fur in 40, 47, 48, 51, 55; tail tip brown in some poses |
| Tabasa | Purple hat and cape, red hair, grey robe | Blond hair, maroon cape, black boots | Red hair, purple cape, grey robe, brown sash | Hat tip skin-coloured in several poses; cat in 39 has skin colours; robe and legs merge in 46 |
| Ibuki | Tan hair, navy mask, ochre top, grey trousers | Beige all over, black block for a belt | Mask, navy collar, ochre arm guards, grey top and trousers, bare knees, ochre ankles | The grey torso is inferred, because the Saturn picture used shows only the crossed-arm stance; robe is one flat colour in 36, 39, 50 |
| Zangief | Brown hair and beard, red trunks, gold trim | Orange-brown hair, no gold | Red only on the trunks, none between the legs, brown beard, red and gold wristbands | Trunks broken up in 50, 52–55, where throws mix two fighters |
| Dan | Pink gi, dark brown gloves | Gi switched between pink and magenta | Pink gi, black belt, dark brown wrist gloves with skin fingers | Gloves pink in 53; gloves and feet share brown in 42, 54 |
| Gouki | Red hair, red-brown skin, dark grey gi | Olive-brown skin, blue-grey gi | Red-brown beads over a grey gi, skin fists, brown wristbands | Bare brown chest in 37, 38, 47, 48; hair colour on the shoulder in 42, 62 |

Pose numbers are the frequency order from `load_poses`. Revision 4 reviewed poses 0–63 of Ryu, Dan and Gouki, and the most frequent 25–50 poses of the others. The open items above were listed for revision 3 and not all were rechecked. Poses after 63 were not reviewed. Revision 5 viewed the most frequent 10–20 poses of the fighters it changed. LCD captures of idle, walk, punch, kick, sweep, launch, air and close attacks were also viewed.

## Known limits

- **Slightly slower.** Lookups run about 2.4% more instructions per tile. Over 2,100 idle frames after an identical start, four of the twelve routes ended 3–14 frames behind T104 (up to 0.7%). The first build was measured on all twelve and ended 0–14 frames behind. It is measured in the emulator, not on hardware. As a result equal frame numbers do not always show equal poses.
- 561 low-impact rows did not fit and show plain skin slots (551 in revision 7). Weighted by how often each captured tile appears, 0.02–0.24% of a fighter's pixels differ from the intended colour; revision 2 gives 0.02–0.21% with the same measurement. The 0.03% stated for revision 2 came from a narrower measurement.
- Card duels use red and blue team ramps. 1,576 of 8,058 observed duel tiles still use a slot whose brightness differs from the source (239 in T104, 341 in the first build, 1,382 in revision 2, 1,473 in revision 3, 1,526 in revision 4, 1,523 in revision 5, 1,528 in revision 7), because the new outlines take the space reserved for them. The duel fights sampled still read clearly.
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
- `audit_t103.py` against T104. Pairs with fewer accent pixels are expected here, because materials moved between slots; this count does not measure visual quality. The dense and contact rows below are from the first build; the legacy rows are from revision 8.

| Suite | Accepted T104 | Accepted T105 | Base-only T105 | Same source pairs | More accent | Fewer accent |
|---|---:|---:|---:|---:|---:|---:|
| Dense P1 | 19377 | 19410 | 0 | 17630 | 14806 | 2785 |
| Dense CPU | 18337 | 18607 | 1 | 11059 | 10076 | 983 |
| Contact P1 | 8370 | 8700 | 13 | 6608 | 5542 | 1052 |
| Contact CPU | 6964 | 7870 | 0 | 4340 | 3856 | 484 |
| Legacy P1 | 11259 | 11385 | 0 | 9086 | 7605 | 1457 |
| Legacy CPU | 10662 | 10857 | 0 | 7019 | 5790 | 1225 |

- Tests: 215 of 218 pass. The three `test_lint_ko` cases need `fonts/Galmuri11.ttf`, which is not in the repository.
