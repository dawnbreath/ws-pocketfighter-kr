# T100 · T99 roster audit against Saturn

Every fighter shows both multi-colour and base-only poses. The most visible idle problem is Felicia, with 30 base-only samples in the 120-frame pre-input window and another 12 in the 48-frame neutral window. Chun-Li passed the directional and attack branches but reverted to three shades during neutral continuation frames 237 through 244. Ryu and Ibuki still have affected actions after T99. No ROM changes.

## Evidence

The owner's Japanese Saturn disc from [T19](saturn-reference-qa.md) ran in Yabause libretro 80f30ebb54f5799b5eab577cef4fffb94c9f5ece using HLE. In Training, default colours were inspected at selection and in battle. The pairs were Ryu/Ken, Gouki/Dan, Sakura/Morrigan, Chun-Li/Zangief, Felicia/Tabasa, Tabasa/Ibuki and Lei-Lei/Ibuki. The reference establishes visible material differences. It does not establish an identical pose, timing or exact RGB target.

T99 SHA-256 was 4e26db3dec4b913fc33a6fa9eb27562ed1c3244e04826a2077eb2f8b616a8c7d. Beetle WonderSwan libretro ran at 4b01295838ea89e3f1355bbe4cb5cf98aa6108cd. Only P1 was scored. Counts below exclude entrances. The example column names an input branch and sample, including recovery or reactions during that input.

| Actor | Base only | Accepted | Low colour candidates | Example | Saturn cues to preserve |
|---|---:|---:|---:|---|---|
| Ryu | 104 | 1000 | 69 | A 30 | White gi, red headband |
| Ken | 42 | 1013 | 98 | Jump 46 | Blond hair, red gi |
| Chun-Li | 8 | 1010 | 4 | Neutral 238 | Blue dress, white hair covers |
| Sakura | 64 | 991 | 86 | Jump B 28 | White top, navy skirt |
| Morrigan | 58 | 901 | 22 | A 22 | Mint hair, purple costume |
| Lei-Lei | 71 | 954 | 96 | Jump B 10 | Blue skin, pink hat, dark clothing |
| Felicia | 159 | 949 | 76 | Idle 4 | Blue hair, white fur |
| Tabasa | 40 | 768 | 160 | Approach B A 38 | Wine-coloured hat, white blouse |
| Ibuki | 17 | 892 | 4 | B 6 | Dark hair, tan cloth |
| Zangief | 35 | 990 | 6 | Jump 36 | Red trunks and boots |
| Dan | 110 | 893 | 67 | Forward 4 | Pink gi, brown hair |
| Gouki | 67 | 983 | 14 | Jump 22 | Red hair, dark gi |

## Sampling and interpretation

From cold boot, wait 400 frames. Tap Start twice then A twice with 4-frame presses and respective waits of 150, 120, 90 and 120 frames. From Ryu the selection routes in table order are neutral, R, DL, D, DR, DRR, DDL, DD, DDRR, DDR, RR and L. Tap each direction for four frames and release for 15. Confirm with A and wait 150. Repeat A with 46-frame waits until P1 palette 12 matches the actor's 16-entry catalogue. The per-actor anchor offsets from that checkpoint in table order are 598, 537, 522, 541, 543, 524, 602, 529, 540, 535, 508 and 636 frames.

- Sample the preceding 120 frames and the next 48 neutral frames. Continue neutral to frame 288. Separately sample entrance every five frames starting at 30 until the pre-input window.
- Reload the anchor for each 48-frame test. Hold each cardinal direction, tap A or B for four frames, crouch with A for four frames then keep crouching, or jump for seven frames then press B for five and release.
- After 42 frames forward, reload for each 48-frame close test. Press A then B or B then A for four frames each, jump eight then A four, crouch twelve then B four, or forward two, release two and forward twenty. Release for the remainder.

Read palette-12 fighter slots from each of the two sprite caches. Decode the 4bpp mirror with OAM flips and compare RGB565 output at every on-screen opaque sample to the LCD. Accept a cache only with at least 300 samples and a full match. Classify as base only when all colours belong to slots 1–3. Flag other samples with fewer than 10% of pixels outside the base shades and black for visual review. This threshold is a triage heuristic. A naturally dark outfit can score low.

Of 12,384 battle samples, 1,040 were excluded, 775 base only, 702 flagged and 9,867 other multi-colour. A further 204 of 763 accepted entrance samples were base only. Repeated poses count repeatedly. The denominator depends on visibility, especially for Tabasa. These rates describe the input set, not all moves or play time. Shared-tile ownership, missing records, and scanout timing require separate diagnosis. The private evidence package contains the comparison report, sample CSV and anchor offsets. No disc data, ROM or screenshots are tracked.
