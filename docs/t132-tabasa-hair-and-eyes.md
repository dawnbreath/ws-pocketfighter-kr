# T132 Hair and eyes of the small Tabasa, belt cloth in the portrait

Input: T117. Output SHA-256: `cdc26e92fbcca934fc0526b97adb3ab5045c3d1efbde4caef670b5a02eff1bcf`, 8 MiB.

## Small fighter (fights, select and versus screens)

- The hair was dark brown with orange dots, near the shades of the skin, and the eyes had no colour. The hair is one red with a few dark strands now, the eyes are blue and white.
- 33 frequent poses are edited by hand in `data/palettes/t132.json`; `tools/repaint_heads.py` copies the dots to poses with the same drawing. 249 tiles change.
- Palette colour 8 of this fighter is a stronger blue (78b → 45d, `tools/rebuild_t132.py`). The blue part of the ball-shaped cat has it too.
- Most of these tiles had a row for all fighters in the first table. `tools/rebuild_t122.py --alone TABASA` changes them in place, as no other fighter shows them. Effect tiles that others show too are left as they were.

## Portrait

- The cloth from the belt is the panel beside the raised thigh, down to its tip; the piece under the thigh (T131) is grey again. Beside the thigh line at x 72-76, y 100-104 there is shade only.

## Build

`rebuild_t119.py T117.ws dumps a.ws`, `repaint_heads.py T131.ws captures... --painted painted.csv --output painted132.csv`, `rebuild_t122.py a.ws new.csv painted132.csv b.ws --alone TABASA`, `rebuild_t132.py b.ws T132.ws`. Captures and CSV files are private.

## Checks

Viewed: the 60 most frequent poses, select screen of all twelve (only this one changed), versus screen on route 8, a fight before and after. Torn frames: 0 on routes 6 and 8. 13 painted tiles stay without their colours, as in T122. Not run: real hardware, Mednafen standalone, emucap harness.

Rare poses can still have the old hair or no eye colour.
