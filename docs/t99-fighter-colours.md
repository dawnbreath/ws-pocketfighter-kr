# T99 · Ryu and Ibuki in the opening battle

The T92 report reproduces on T98. On a CTB4 miss the copier expands a tile with zero upper planes, so only shades 1 through 3 of the fighter palette appear. A stance can alternate between fully coloured and almost entirely skin-toned. Across 360 samples T92 and T98 had identical fighter slot mirrors, palettes 12 and 13 and sprite inputs. Their backgrounds differ.

T99 adds 195 canonical entries across four Ryu and eleven Ibuki drawings. Hand-authored material regions cover the gi, gloves, headband, hair, clothing and attack forms. Each proposal checks the cropped source fingerprint and reverses OAM flips before encoding. The builder preserves transparency and existing rows, rejects conflicting proposals and skips sparse and single-shade strokes. Two simple strokes in the first trial also appeared on a card border and changed 80 pixels in each of two screenshots. Excluding single-shade strokes fixed both. New canonical entries can still affect identical tiles elsewhere. No assembly or gameplay logic changed.

## Reproduction

Use the T98 ROM, the local Mednafen 1.0.0 capture setup and the same dependencies as T98. The capture starts cold and saves every frame from the fight marker in regress.SEQ. Use a separate empty directory for each run.

```sh
export PYTHONPATH=tools:tools/mock
python tools/check_t99.py capture T98.ws frames98 "$EMUCAP" "$MEDNAFEN"
python tools/rebuild_t99.py T98.ws frames98 T99.ws
python tools/check_t99.py capture T99.ws frames99 "$EMUCAP" "$MEDNAFEN"
python tools/check_t99.py compare frames98 frames99 counts.csv
python -m unittest discover -s tests -v
```

Both builds produced SHA-256 `4e26db3dec4b913fc33a6fa9eb27562ed1c3244e04826a2077eb2f8b616a8c7d`. All 178 tests passed.

## Evidence and limits

- All five pre-fight LCDs matched. 252 of 360 battle LCDs changed. Ryu gained upper-plane pixels in 146 frames and Ibuki in 167. These counts overlap and include occluded sprite pixels. Ryu's frame 5 rose from 33 to 452 and Ibuki's frame 255 from 3 to 609.
- Both sprite caches, 2bpp fighter VRAM and palette RAM matched throughout. The staging buffer differed at five samples. Frame 295 had 17 changed LCD pixels within an effect sprite outside the fighter masks. Its tile mirror matched at the snapshot. Scanout timing remains open.
- All 56 Tabasa card captures matched T98. Across eight controlled stages the 32 earlier LCDs matched and the 16 battle LCDs including restores changed by 310 pixels each. A fresh session restored all 15 selected battle states exactly.
- Both patch formats reproduced the target from 12 bases including T92. The private review archive includes a 360-frame comparison with T92 and T98, 15 battle states and 16 stage states. Chromium passed 30 comparisons and 144 stage selections.
- Other actors, unseen poses, shared tiles outside these routes and hardware timing still need review. The four outstanding Korean card prompts from T98 remain open.
