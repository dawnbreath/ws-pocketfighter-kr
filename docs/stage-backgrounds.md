# T77 battle backgrounds

All eight WonderSwan battle descriptors have a matching Japanese Saturn stage. In cartridge order they are the bar, toy shop, ski slopes, beach house, Chinatown, furnace hall, moonlit cavern and mansion. The recipes use the same order as ST00.PAC through ST07.PAC.

## Build

Use the T76 fighter shards, the Japanese WonderSwan cartridge in `orig/pf.ws`, and the MODE1/2352 data track from Pocket Fighter for Saturn. The verified track 1 SHA-256 is `b3d8134cb472326dd125821e3795385fa746db7ef303106e46b2dec1f4642d7b`. The review build used Pillow 12.3.0 and NumPy. Median-cut palette fitting runs on the build machine.

```sh
export PF_HYBRID=1
export PF_FIGHTER_PALETTES=data/palettes/roster.json
export PF_CLASS_SHARDS=work/T76/tables/4
export PF_STAGE_BACKGROUNDS=1
export PF_SATURN_TRACK="/path/to/Pocket Fighter (Japan) (Track 01).bin"
python tools/build.py out.ws --img --ko text/ko/story.json text/ko/fixed.json text/ko/wg.json
```

The normal local disc location is `work/saturn-reference/disc/`. Sharded builds enable backgrounds when this data track or an explicit track path is present. `PF_STAGE_BACKGROUNDS=0` reproduces T76 from the same fighter tables.

## Colour and memory

The builder decodes the Saturn VDP2 palette, character patterns and three pattern-name layers. Stage-specific landmarks align shared objects across the two world maps. The distant layer supplies colour at parallax margins. The WonderSwan pattern supplies local luminance edges. A tile uses a single hardware palette and each stage has four background rows. Static tiles can use indices 1 through 15. Animated tiles retain their native IDs and flips and use their original four shade indices. The recipe and input assets fully determine the output.

Stage entry at 4000:8787 uploads static tiles once. The eight blocks occupy expansion banks CE and CF. Bank 1 tile RAM begins at 8800 for these patterns and the highest upload ends at BFDF inclusive. Existing bank-0 shadow, fighter mirror, context map and Korean text storage retain their ranges. The loader uses six bytes starting at 8380 for a bank, offset and validity marker. Stage lighting selects one of sixteen precomputed RGB444 tables on a palette input change. The bank-0 transparency scan ignores bank-1 cells. Camera updates use the original scrolling maps. The maximum measured upload is 14,304 bytes.

## Verification

Two builds reproduced SHA-256 `023a617abcbd48f26e60a7ac569316c3f2f00e447da5b50ccfac0a08841da433`. The background-disabled build reproduced the released T76 hash. The original and incremental IPS and xdelta patches each decoded to the T77 hash. The unit suite passed 106 tests.

Eight emucap/Mednafen battles ran through the actual stage loader. A test snapshot at the loader entry selected each descriptor in turn by setting the stage number. The release cartridge uses the game's normal stage selection. Captures covered BG X-scroll values 0 and 224. For all eight active battle snapshots, the loaded tile bytes, palette table and visible background pixels matched the cartridge and the captured LCD. There were 174,767 compared static pixels and 9,397 compared pixels in native animation slots. The check excludes the foreground and current and latched sprite rectangles. All eight review snapshots restored their paired LCD exactly.

```sh
python tools/check_stage_frame.py out.ws states/ST00.mcs paired-ST00.png
```

The T76 and T77 cold title, menu and three story captures were pixel-identical. The eight paired battle-entry samples had identical HUD name tiles, foreground maps and fighter palette rows. The complete fighter classifier and palette data matched T76 in all shards. Equal elapsed time from stage entry can produce a different fighter animation phase after the tile upload. Physical hardware timing and exhaustive visual coverage of effects are open. Image-text translation and fighter pose coverage remain tracked separately.

## T78 palette fitting

T78 uses the same eight Saturn references, landmarks, WonderSwan source patterns and stage loader as T77. The build assigns static tiles to the four hardware rows, alternately refitting the eleven available colours in each row and selecting a row for each tile. It then fits those colours to the actual indices left after repeated native patterns share a packed tile. The game uses the resulting ROM data directly.

The table measures weighted squared error against the same registered RGB444 target used for T77. For each static pixel the weights on squared red, green and blue differences are 2, 3 and 1. It measures palette reproduction after registration. The animated slots have a separate four-shade constraint.

| Stage | T77 full-map static error | T78 full-map static error | Reduction |
| --- | ---: | ---: | ---: |
| Bar | 141652 | 109667 | 22.6% |
| Toy shop | 123309 | 117736 | 4.5% |
| Ski slopes | 145249 | 116852 | 19.6% |
| Beach house | 149946 | 133359 | 11.1% |
| Chinatown | 190830 | 172784 | 9.5% |
| Furnace hall | 128710 | 115672 | 10.1% |
| Moonlit cavern | 146305 | 117723 | 19.5% |
| Mansion | 136999 | 131067 | 4.3% |

Emucap captured stage entry and combat for each of the eight stages. Across the 16 paired LCDs, 345,623 visible static background pixels matched their respective decoded cartridges. Their error against the registered target fell from 1,171,226 to 984,555. All 16 pairs improved. Another 23,581 visible animation-slot pixels passed the LCD check. The 810 animated map cells and their colours at every brightness level matched the T77 cartridge. The HUD map, fighter palette rows and fighter tile mirror matched T77 in every pair. Five cold title/menu/story screenshots matched pixel for pixel. All eight T78 combat snapshots restored their LCD.

Build with the command above. T78 SHA-256 is `27fcd00bc9064b28b4fa6b13649ef0502111c303194936900772709d385042c1`. The original and T77 IPS and xdelta patches reproduced this hash. The suite passed 107 tests. Actual hardware timing and side-by-side checks of every animation frame remain open.

## T79 background spectators

The previous whole-stage comparison missed small figures. In Dee Jay’s bar the Saturn scroll plane already contains Cammy and E. Honda. Local registration transfers the blond hair, cap and green costume of Cammy, and the light green and blue-violet stripes and belt of Honda. Build-time palette fitting reserves ten sampled RGB444 swatches for each of the two figures and weights the other registered guests when choosing tile variants. The 44 registrations cover groups, individual figures and associated display details across the eight stages. Separate Saturn actors use the stage PAC’s sprite pixels (0x106), sparse column-major layouts (0x107) and RGB555 rows (0x108). Their colour samples retain native WS shading.

The WS stage camera uses six transfer descriptors per stage. The first three supply the left edge and the last three supply the right. The same native VRAM index can refer to entirely different people on opposite sides, and the T78 colour mirror could show the old drawing after a camera move. All 810 formerly streamed cells resolve to specific ROM patterns on the appropriate side of the world map. The stage builder now packs these patterns with the interior art into the existing bank-1 upload. The original game still performs its regular camera transfers. This revision changes colour data and stage maps in the cartridge and uses the T78 runtime hooks.

Run the build above and use the scene checker with each paired capture:

```sh
python tools/check_stage_frame.py out.ws stage.mcs stage.png --original orig/pf.ws
```

At camera X-scroll 224, 0 and 32, 24 Mednafen LCD captures matched 551,006 exposed background pixels. For 1,020 visible occurrences of edge cells the live original 2bpp pattern bytes also matched the predicted left/right ROM source. Across 43 registered regions, 111 comparisons of mutually visible pixels improved absolute RGB error against the local Saturn samples compared with T78. The upper right balcony was above these gameplay viewports. Its 713 cartridge-map pixels were checked separately. The artist-authored registrations approximate poses that differ between ports.

At stage entry, Cammy’s mean absolute RGB channel difference from the registered Saturn crop fell from 50.19 in T77 to 18.75 in T79 over 504 visible pixels. Honda’s fell from 48.38 to 14.83 over 996 pixels. Both figures displayed all ten fixed colours during entry and combat. All eight combat states restored, and the title, menu and three Korean story captures matched T78 pixel for pixel. The 16 entry/combat pairs had identical HUD maps and fighter palettes. Seven combat captures differed in fighter animation phase. In 32 subsequent frames per stage, all 488 fighter samples with matching native pattern buffers reproduced the same colour buffers as T78. The other 24 had no corresponding native pose within that window. Physical hardware was not tested.

T79 SHA-256 is `73e4752c565d8277e2107e4234f60d2a9e050b99b85a42bc5cc638af5b63608f`. Both IPS and xdelta decoded to this hash from each of the original, T77 and T78 cartridges. The review bundle includes entry and right-camera bar states as well as one combat state per stage.

## T80 scenery details and bartender

The build registers 57 smaller regions from the Saturn scenery in `data/stages/details.json`. Both rectangles use 288×208 world coordinates with exclusive right and bottom edges. Area sampling transfers local colour. Native luminance supplies linework and a three-pixel edge blends each region into the surrounding drawing. Guests take precedence where rectangles overlap. For the bartender, `accents` holds local rows of the form [RGB444, y, first x, exclusive end x]. The tooth highlight, blue-gray tooth shadow, forehead and yellow fabric follow the WS pixels and use colours sampled from Saturn sprite frame 0.

| Stage | Regions | Examples | T79 RGB error | T80 RGB error |
|---|---:|---|---:|---:|
| Bar | 8 | Bottles, wall lamp, stools | 38.31 | 25.07 |
| Toy shop | 6 | Tree, wrapped presents, window shelf | 41.23 | 21.60 |
| Ski slopes | 7 | Chairlift, lodge gable, igloo entrance | 34.48 | 18.68 |
| Beach house | 8 | Awning, stairs, animal ornament | 43.88 | 19.87 |
| Chinatown | 6 | Dragon, stall curtain, lantern | 34.98 | 19.40 |
| Furnace hall | 8 | Furnace, flue, books, chairs | 28.46 | 15.25 |
| Moonlit cavern | 7 | Castle, wheel, hanging lamp bracket | 39.98 | 17.76 |
| Mansion | 7 | Chandelier, arched windows, sofa | 26.60 | 16.01 |

The table measures mean absolute channel error (0–255) on the compiled maps against the locally registered, area-sampled Saturn images. Overlapping foreground guests, later prop rectangles and transparent Saturn pixels are excluded. In 24 Mednafen captures all 57 regions appeared at least in part. All 152 comparisons of the same exposed pixels across versions moved closer to their reference. The scene checker matched 551,006 exposed LCD pixels and 1,020 occurrences of native camera cells.

All 32 marked bartender pixels showed their intended Saturn RGB444 colour at entry and at both camera extremes. At entry the error on Cammy's 504 exposed pixels fell from 18.75 to 16.27, and on Honda's 996 from 14.83 to 8.04. T80 displayed all ten specified colours for each guest at all three camera positions. A recount of the T79 entry LCD against the current ten-colour lists found eight on Honda and ten on Cammy.

The HUD map, fighter palettes and fighter tile mirror matched T79 on all 16 paired entry/combat states. Eight combat saves restored the captured LCD. Title, menu and three Korean story captures matched T79 pixel for pixel. Stage graphics, stage maps and the cartridge checksum account for all changed ROM bytes. The suite passed 111 tests. Six verified xdelta/IPS patches from the Japanese original, T77 and T79 produced T80 SHA-256 `17932ddd17dd24476c645a54bc92f55f78bba64c89e47fb8bf8d2f4850ec012f`. These measurements cover the listed regions and camera positions in Mednafen. Physical hardware and exhaustive animation coverage remain open.

## T81 remaining scenery

T81 registers 35 additional scenery details with the Japanese Saturn stage art. The list in `data/stages/scenery-insets.json` uses the same world coordinates and exclusive rectangle bounds as the earlier registrations.

| Stage | New regions | Examples |
|---|---:|---|
| Bar | 2 | Upper balcony rails and counter footrail |
| Toy shop | 4 | Roof corner and bridge arches |
| Ski slopes | 5 | Right chairlift, red pylon padding and snowbank |
| Beach house | 5 | Mast, palm trunk and pier timbers |
| Chinatown | 4 | Gate post, shop eaves and side canopy |
| Furnace hall | 4 | Ceiling drawings, wall niche and library ladder |
| Moonlit cavern | 6 | Overhanging roots, wagon skull crest and body |
| Mansion | 5 | Upper oval window, smaller windows and courtyard carriage |

The build fits indices within the existing stage palettes after the main colour fit. When a flipped or repeated tile is shared, its users must all retain the original colours on protected pixels. A tile used once can select another palette row that meets the same constraint. The packed tile inventory, brightness tables and upload sizes are identical to T80. Across the eight full maps 17,382 pixels changed. All 432,865 pixels outside the eligible regions, including all previously registered guests and props, matched T80 exactly. Over the 46,367 eligible pixels the area-weighted mean absolute channel error against the registered Saturn crops went from 33.23 to 24.03 (0–255 scale). All 35 regions improved on the full maps.

For each stage we captured the top of the scenery 84 frames after the stage loader entry, the standing entry view, active combat on the left and combat on the right. The 32 paired Mednafen captures had 28,880 changed LCD samples, all at the coordinates of actual changes in the map. The scene checker matched 760,110 exposed background pixels and 1,204 native camera-cell occurrences. Of 107 jointly visible comparisons, 104 improved and three had equal error where only part of the object was exposed. Every region improved in at least one capture. The bartender's 32 accents and both ten-colour guest palettes matched T80 in the three bar combat/entry views.

We restored all 17 delivered states (eight fights, eight intros and the right-side ski camera). The title, menu and three Korean story screens matched T80 pixel for pixel. All 16 paired entry/combat states had matching HUD maps, fighter palettes and fighter tile buffers. The test suite passed 112 tests. Two source builds produced SHA-256 `5081bfd05fceaacf5497cb81380ed134d889a9ae023b32280ce43a949b2c3448`. The original, T77 and T80 IPS and xdelta paths all reproduced those bytes. The gallery uses complete cartridge-map crops followed by paired emulator screenshots. Hardware and exhaustive animation coverage remain open.

## T82 upper and outer scenery

The 38 local registrations in `data/stages/scenery-edges.json` cover the bar roof and balcony supports, both toy shop walkways, the left chairlift and distant peaks, beach shop timbers and waterline, Chinatown's upper windows and paving, the clock case and fireplace base, cavern rocks and the mansion's curtain, portrait frame and stair edges.

The native tile inventory constrains each registration. In an initial build the beach waterline retained every T81 pixel, and the left roof truss could change only 22 pixels, because the patterns were shared with protected scenery. The build can now select another packed pattern already used for the same native source with the destination cell's original flips. It chooses among the existing palette rows and rejects a candidate if any pixel outside the eligible area would change colour. This works at build time with the existing stage upload and brightness tables.

| Stage | Regions | Changed map pixels |
|---|---:|---:|
| Bar | 5 | 10,789 |
| Toy shop | 5 | 5,963 |
| Ski slopes | 4 | 2,855 |
| Beach house | 5 | 980 |
| Chinatown | 6 | 6,271 |
| Furnace hall | 5 | 3,511 |
| Moonlit cavern | 2 | 1,696 |
| Mansion | 6 | 6,697 |

The full maps have 38,762 changed pixels and preserve all 402,466 pixels outside the eligible regions. On the 76,766 eligible pixels, mean absolute channel difference from the registered Saturn colours fell from 28.59 to 20.43 (0–255). Each region improved. The beach waterline accounted for 32 changed pixels. On the three combat/entry bar views all 32 bartender accents and both guests' ten selected colours matched T81.

The 32 T81/T82 Mednafen screenshot pairs cover the upper intro, standing entry and both horizontal camera extremes. The scene checker verified 760,110 exposed background pixels and 1,204 native camera-cell occurrences. All 59,535 changed LCD samples corresponded to differences in the decoded stage maps. All 38 regions improved in at least one actual capture. Of 122 object/view comparisons, 119 moved closer to Saturn and three partially exposed views had equal error.

The HUD, fighter palettes and fighter tile buffers matched on all 16 paired entry/combat states. Title, menu and three Korean story screens matched T81 exactly. All 17 packaged states restored their LCD, including the right-side Chinatown state. The test suite passed 113 tests. All six original/T77/T81 IPS and xdelta paths produced SHA-256 `b8c578b77931e994e16aebb165455f90a922429ebfff837882c2ddea696894c7`. The gallery shows full cartridge-map crops and a paired Chinatown combat screenshot. Testing covered Mednafen and the recorded poses and camera positions.

## T83 backdrops between registered scenery

The second layer in `data/stages/scenery-edges.json` registers 33 additional areas on the eight stage maps. The offline builder fits the original regions first, then locks them while it fits later layers with the same tile inventory. Stage code, VRAM allocation and upload sizes are unchanged. The bar sign and toy shop billboard lettering lie outside the new areas.

| Stage | Examples | Regions | Changed map pixels |
|---|---|---:|---:|
| Bar | Roof opening, overhead panels and left doorway | 4 | 4,210 |
| Toy shop | Night sky around the billboard and east arcade | 4 | 2,123 |
| Ski slopes | Aurora, western skyline and snow dome | 5 | 6,398 |
| Beach house | Sky, western sea and front boardwalk | 4 | 1,711 |
| Chinatown | Cloudbank, roofline and stone paving | 4 | 2,360 |
| Furnace hall | Ceiling painting, open hall and rug | 4 | 7,524 |
| Moonlit cavern | Cavern roof, gorge and carriage paving | 4 | 6,088 |
| Mansion | Wall below the portrait, courtyard floor and sky | 4 | 1,325 |

The decoded cartridge maps have 31,739 changed pixels. All 377,991 pixels outside the eligible areas match T82, including all prior spectator and scenery rectangles. Each of the 33 regions improved against its registered Saturn sample. On the 101,241 eligible pixels the mean absolute RGB channel difference fell from 18.90 to 13.93 on the 0–255 scale. During visual review the mansion sky registration was narrowed to exclude the curved building silhouette and the boardwalk registration was restricted to its upper plank. The gallery shows eight examples at a common scale per row and matched ski-stage LCDs.

Across 32 paired Mednafen views, the stage checker matched 760,110 exposed background pixels to the cartridge. All 43,582 changed LCD pixels were at coordinates that changed in the decoded stage maps. Of 90 region/view observations, 85 moved closer to Saturn and five tied. The HUD, fighter tile buffer and fighter palette rows matched T82 in 16 entry/combat pairs. Title, menu and three Korean story screenshots matched on cold boot. All 17 delivered states restored the recorded LCD. The 113 repository tests passed and all six original/T77/T82 IPS and xdelta patches decoded to SHA-256 `33228f64ef7e4c6f2311232b0565180b42b60e5e05be3efc3901987fe4c7b6f6`. These comparisons cover the recorded scenes on the emulator.

## T84 beach elephant and stage fittings

The blue head on the beach elephant came from sampling the sea behind it. The Saturn beach scroll plane contains the body and water. Its stage sprite layouts add the head, trunk and body accents separately. On the WS drawing the eye, upper edge and trunk best matched Saturn head frame 14 with body frame 13. Both are decoded from ST03.PAC at build time. The right-facing head occupies world coordinates (213, 133) through (243, 184).

The scenery fit can now use a sprite's alpha channel in a later layer. At explicitly named scenery overlaps, the opaque elephant artwork takes precedence over earlier background samples. The seated swimmer and hanging guest retain their opaque pixels, including where their bounding boxes overlap the elephant. Three previously unallocated 32-byte stage tiles hold cell variants that would otherwise share pixels with the sea. This raises the beach upload from 14,208 to 14,304 bytes inside the existing bank. Stage-loading code, palette and brightness tables, and fighter tile allocations match T83.

| Stage | Added regions | Examples | Changed map pixels |
|---|---:|---|---:|
| Bar | 3 | Checkerboard ceiling and counter rim | 1,944 |
| Toy shop | 4 | Western roof mascot and arcade pier | 1,928 |
| Ski slopes | 4 | Upper lift canopy and snow between the lodge and children | 4,652 |
| Beach house | 5 | Elephant head, neck, back and legs, open sea and western pier post | 3,013 |
| Chinatown | 3 | Shop footing, awning fringe and gate crossbeam | 1,206 |
| Furnace hall | 3 | Clock cornice, cabinet sill and ceiling border | 2,692 |
| Moonlit cavern | 4 | Left vault, moonlit wall, wagon rear and bridge stones | 3,347 |
| Mansion | 4 | Upper window surround, outer cornice and floor by the curtain | 2,465 |

All 30 regions improved against the registered Saturn pixels. Mean absolute RGB channel error on 40,467 eligible pixels went from 30.10 to 18.48 on the 0–255 scale. There were 21,247 changed pixels across the eight maps, including 362 in earlier beach rectangles where the elephant is in front. All 438,765 pixels outside the eligible mask matched T83. The bar's Cammy, Honda and bartender pixels matched exactly.

The review state `elephant-right.mcs` exposes all 955 opaque pixels of the registered head sprite on the native LCD. `cave-lintel.mcs` captures frame 118 from the stage selector read. In the T82/T83 comparison six previously unobserved changed stone pixels are visible at world X 240 and 248 and Y 12–14. The rest of that upper-right stone was verified on the full cartridge map. Comparisons use Mednafen. Physical hardware and other animation poses remain unverified.

The 32 paired intro, entry, combat and right-camera LCDs showed changes in all 30 registrations. The frame checker matched 766,636 exposed background pixels and 1,166 native camera cell occurrences. All 28,780 changed LCD pixels lay at changed cartridge-map coordinates. The exposed-head state reduced mean RGB error across all 955 head pixels from 76.00 to 23.69. HUD maps, fighter tile buffers and fighter palette rows matched in the 32 pairs. Five cold title, menu and Korean story screens matched exactly. The 19 packaged states restored, 114 repository tests passed, and all six IPS/xdelta paths from the Japanese original, T77 and T83 decoded to SHA-256 `f2bf3510c42beeb287e26f4bfccdf7e6db336f42de7e25496b29cf8aa57b4d34`.

## T85 — Individual stage sprites

The two ski children were each sampling a frame that contained both children. The moonlit carriage had separate wheel sprites, and the mansion's marching group contained three costumed children and two skeletons. The courtyard horse also had its own sprite. The build now crops each component before scaling. It mirrors the third marching child and uses the same transformed alpha mask when protecting already-painted pixels. These matched poses retain 30% of the portable luminance adjustment. The adjustment for other poses still defaults to 80%.

| Stage | Saturn source frames | Changed map pixels |
|---|---|---:|
| Ski slopes | ST02 frames 85 and 86, one parka per crop | 774 |
| Moonlit cavern | ST06 frame 24, large and small wheels | 1,608 |
| Mansion | ST07 frames 22, 6 and 7 for the procession, frame 63 for the horse | 2,507 |

The ten sprites and their three surrounding scenery regions cover 6,962 eligible pixels. Across all eight maps, the 4,889 changed pixels fall within this area. Mean absolute RGB channel error against the registered Saturn samples fell from 37.08 to 20.71 on the 0–255 scale. Every region improved individually. The gallery places the extracted Saturn components at handheld scale for comparison. The paired LCD images use actual emulator output.

Two independent builds produced SHA-256 `7b3605cce422d8822aa1d345a29297fbee2498397a36a8885206b85dc85ec62b`. The cavern uses two further 32-byte tiles and the mansion one. Each now uses 14,304 tile bytes within its existing stage bank. The code, font allocation and stage palette tables match T84. In 32 paired stage captures the checker verified 766,636 exposed background pixels and 1,166 native camera cell occurrences. All 13 regions appeared in gameplay. The 12,150 changed LCD pixels were confined to changed map coordinates. HUD maps, fighter pattern buffers and fighter palettes matched on every pair. Five cold title, menu and Korean story screens matched T84 exactly. The test suite passed 115 tests. All 19 supplied states restored and the IPS/xdelta paths from the original, T77 and T84 produced the same target. The four stage palette rows limit the colour match, particularly the yellow parka. Physical hardware remains untested.

## T86 — Spectators in the Saturn background artwork

Twenty close-ups use the figures and objects painted directly into the Saturn background. Seven further registrations pick out scenery such as the rock ledge beyond the ski lift, timbers below the hut stairs, the carved stone below the cavern skull and the mansion chandelier. The build now scales the existing luminance correction for each matched detail. A lower scale retains the Saturn shading where a face, coat or stone carving lines up with its handheld drawing. Other registrations use the existing default. The stage palettes and the tile upload sizes match T85.

| Stage | Regions | Examples | Changed map pixels |
|---|---:|---|---:|
| Bar | 9 | Balcony faces, doorman, counter and booth patrons, cashier | 4,512 |
| Toy shop | 4 | Centre display toy, window doll, visitor below the window and archway figure | 1,420 |
| Ski slopes | 1 | Rock ledge beyond the right pylon | 177 |
| Beach | 3 | Palm climber, west pier visitor and hut stair timbers | 1,052 |
| Chinatown | 2 | Left diner and figure under the parasol | 637 |
| Furnace hall | 2 | Guest beside the furnace and west wall sconce | 446 |
| Moonlit cavern | 3 | Hanging lantern, skull pedestal carving and teeth of the stone arch | 2,107 |
| Mansion | 3 | Portrait, guest on the stairs and gilded chandelier arms | 1,064 |

Across 22,029 eligible pixels, mean absolute RGB channel error against the aligned Saturn samples fell from 29.46 to 15.43 on the 0–255 scale. Each of the 27 regions improved. The 11,415 changed map pixels all lie in those regions. Cammy, Honda and the bartender matched T85 throughout their rectangles.

The 32 paired emulator captures showed changes in all 27 regions. The checker verified 766,636 exposed background pixels and 1,166 native camera cell occurrences. The 22,089 changed LCD pixels were confined to changed map coordinates. The HUD maps, fighter pattern buffers and fighter palette rows matched T85 in each pair, as did five cold title, menu and Korean story captures. Two additional same-input comparisons expose 697 of 713 pixels around the upper-right balcony couple and all 510 pixels around the west pier visitor. In these views, respective mean RGB errors fell from 36.34 to 19.45 and from 52.35 to 22.81.

Two builds reproduced SHA-256 `51caa8e10776ba862c9c19e90bcef3d1ac60d9666515f746830d7d466a397164`. All 20 supplied states restored and the original, T77 and T85 IPS and xdelta patches decoded to these bytes. The test suite passed 116 tests. The palette still approximates the Saturn hues. Physical hardware remains untested.

### Isolated LCD and startup checks

Colab builds a pinned Beetle WonderSwan core for either input mode. The equivalent Cloud Shell invocation is below. The toolchain requires Git, Make, a C/C++ compiler, Python 3.11+, NumPy, Pillow 12.3.0 and xdelta3. Use private paths outside this checkout for both output directories.

```sh
bash tools/build_lcd_probe.sh "$HOME/pf87-lcd"
PYTHONPATH=tools:tools/mock OPENBLAS_NUM_THREADS=1 python tools/rebuild_t87.py \
  "$HOME/Pocket Fighter.ws" "$HOME/Pocket-Fighter-KR-T86-review.zip" \
  "$HOME/Pocket Fighter (Japan) (Track 01).bin" "$HOME/pf87-candidate" \
  --lcd-probe "$HOME/pf87-lcd/lcd-probe"
```

For a map-only comparison omit the Korean build and xdelta3. This path constructs both map layouts in memory and never boots, exports or packages either layout.

```sh
PYTHONPATH=tools:tools/mock OPENBLAS_NUM_THREADS=1 python tools/rebuild_t87.py \
  "$HOME/Pocket Fighter.ws" "$HOME/Pocket Fighter (Japan) (Track 01).bin" \
  "$HOME/pf87-maps" --lcd-probe "$HOME/pf87-lcd/lcd-probe"
```

For each version of each stage, the probe copies the compiled map, normal-brightness palette and tile planes into a standalone 64 KiB display cartridge. It renders world origins (0,0), (64,0), (0,64) and (64,64) with the same horizontal VRAM wrap used by the game. Each 224 × 144 RGB565 image must match its compiled crop. It also saves core state, clears the tile map, requires a visible change and restores the previous frame. The 32 views per version overlap and jointly cover every map pixel. Each STxx-LCD.png joins the two reconstructed views. White in STxx-changes.png identifies pixels that differ between emulator outputs. The masks must match the compiler differences exactly. The per-stage counts in `isolated-lcd.json` count overlapping changed pixels only once.

Only when a compatible Korean base is supplied, a separate pass boots the two supplied 4 MiB builds in fresh emulator processes with no input. It rejects differences in the first 180 frames and saves checkpoints 60, 120 and 180 in `boot-60-120-180.png`. The Beetle probe transfers the control state saved after frame 120 into the candidate process after its 180-frame cold run. Every resumed frame must match the control at frames 121 through 180. Only a numeric report and the existing boot image are saved. The state stays in memory. This check does not read the 20 historical Mednafen saves. The report is saved as `boot-replay.json` only for cartridge builds. The generated fixtures cover matching and mismatching display cartridges and a substituted snapshot from another stage with identical cold frames. These checks leave in-game camera timing, sprites, HUD, later Korean menus and original Mednafen save compatibility for paired gameplay tests.

### T87 colour fitting for shared patterns

The 17 new outer scenery rectangles opt into `fit_shared`. The compiler tests one alternative palette row at a time for a painted cell sharing a pattern. It retains one pattern for the whole group, rejects any change to unpainted pixels, and keeps existing indices on equal cost. If earlier variant selection left unreferenced slots inside the uploaded tile range, the existing actor allocator can use those slots for the largest remaining scenery errors. It cannot grow the upload for these rectangles. T86 has no such flag. The existing Chinatown seed and corrected paving passes stay separate.

The generated fixture compares the new fit with the same registrations without this option. It checks all eight brightness tables and upload headers against the control build. Raw RGB error decreased slightly in both ski sky samples and stayed level elsewhere on the fixture. Private Saturn measurements must come from the separate per-region report. No game-side code or save format is changed.

### T86 reference sheet and local corrections

The private comparison sheet has ten aligned Saturn, T85 and T86 crops. The following measurements count each source pixel once after verifying every nearest-neighbour repeat. Error is the mean absolute difference per RGB channel from the displayed Saturn crop (0–255). The figures cover the complete rectangles, including any overlaps.

| Crop | Pixels | T85 | T86 |
|---|---:|---:|---:|
| West balcony faces | 1,628 | 44.47 | 15.60 |
| Upper balcony couple | 713 | 35.99 | 19.45 |
| Cashier | 420 | 35.36 | 13.98 |
| Shop arch figure | 775 | 27.58 | 16.03 |
| Ski ledge | 600 | 33.44 | 25.68 |
| West pier visitor | 510 | 52.35 | 22.81 |
| Left diner | 992 | 23.69 | 13.99 |
| Furnace guest | 660 | 27.05 | 17.40 |
| Skull pedestal | 1,728 | 30.28 | 17.95 |
| Portrait | 609 | 32.43 | 14.86 |

The two largest remaining whole-crop errors motivated a final fit after tile sharing is settled. ST02 excludes the 288 pixels protected by the evergreen registration, leaving 312 pixels with a T86 sheet error of 19.02. ST03 uses the original visitor registration and its existing foreground priority for 510 pixels. After the first two corrections, the other 25 registered T86 details were included in the same per-stage pass. The 27 details cover 21,949 eligible positions. Together with the paving and 17 margins, the 45 samples cover up to 42,598 positions before alpha masking. The private Colab ZIP includes T87-review-ko.csv with Korean location names, counts, error values and filenames of the corresponding comparison strips.

The final fit keeps the tile IDs, flip flags and palette rows. Each changed pixel must strictly reduce the sum of absolute RGB channel differences to its registered Saturn sample. A loss or tie in any changed occurrence of a shared pattern vetoes that index choice. Unpainted pixels stay locked. The output check independently compares decoded T86 and T87 previews. Sheet measurements establish the baseline only. Real T87 results require both original dumps.

### Recovery from T76

The private rebuild accepts a T76–T86 cartridge, a patch made against the Japanese original (.ips, .xdelta or .xdelta3), or a review ZIP. If the archive has multiple bases, use a file with original in its name or a from-original directory. If the selection is ambiguous, provide the individual original-based patch. No saves in the archive are loaded or extracted.

T76 recovery requires NASM. Only the published T76 SHA-256 `982154f6267b665396aaadfd584cc8c63bc6f8be1a0e28d2cfbcecb6996fcc30` activates it. The builder checks all 17 copies of the pre-stage routine and the unoccupied stage banks, updates the colour code before the scene lookup at +0800, and installs the same stage hooks used by the full build. The 16 fighter tables, palettes and Korean text are retained. T77–T86 skip this conversion. Every T87 cartridge requires the reconstructed T86 SHA-256 before candidate generation.

CI assembles the historical T76 and T86 sources against generated inputs and tests the patch formats. Reproduction with private T76 game data remains pending.

### T57 background preview

Only the historical T57 SHA-256 `e05845023a43769875dc479021741ab92aca7f3da3e84272c8f434408c911ffe` selects this separate preview. Supply that cartridge, an original-based patch, or a review ZIP containing it instead of the T76–T86 input. The checkout must include T57 commit `59fc52a383d9ba8e545cdbe3bdc14cec2539949f`. Use NASM and the same private paths and LCD probe as above.

The preview keeps T57's Korean content, character palette data, table format and battle timing. It incorporates the two stage-related colour code sections from the pinned T86 source and the existing stage loader and lighting hooks. Later fighter artwork and timing fixes are absent. Only the stage map comparisons use the T86 and T87 labels. Boot comparison uses the supplied T57 versus the preview.

The output is named T57-stage-preview.ws. The two patch sets under T57-stage-preview apply to the original and T57 respectively. Use a separate save directory. No prior save compatibility has been verified. The generated-input tests cannot establish that the private archive contains a suitable patch or that combat works on this build.

### Private Drive inputs

The Colab form offers T57 Drive preview, manual T76–T86 input and maps only. The first mode requests Google authentication inside the user's Colab runtime. It queries exact filenames for the historical T57 restart ZIP, original WS and Japanese Saturn 7z. It checks Drive's SHA-256 before downloading and checks the downloaded bytes again. The runtime prompts for missing inputs if Drive access or lookup fails. It does not change sharing permissions or write back to Drive.

For the known T57 backup digest the reader counts patch, cartridge and state entries, then tests candidate patches against the original WS in memory. Only the documented T57 cartridge digest passes. No state is extracted. Other review ZIPs retain the original-base selection rules. The integration test uses generated wrong, damaged and matching patch entries. Actual private archive contents and Google authorization must still be verified in Colab.

### T87 follow-up using the T86 review sheet

Measured the private T86 comparison sheet from the T86 handoff. These are historical T85 and T86 results. They do not measure a T87 build. Each row below uses the full displayed crop, including protected and overlapping areas. T87's build report instead applies the protection masks.

The 1032 × 1660 sheet contains Saturn, T85 and T86 strips. Coordinates below give the left edge of each strip and their shared top edge in the original sheet. Count each uniform zoom block once. All three strips passed the uniform-block check. Compare the sum of absolute channel differences against Saturn at each pixel. MAE divides the total by three times the pixel count. A tie includes different colours with the same total error.

| Region | X coordinates | Y | Zoom | Pixels | T85 MAE | T86 MAE | Better | Tie | Worse |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| West balcony faces | 376, 621, 857 | 614 | 2 | 1628 | 44.47 | 15.60 | 1135 | 393 | 100 |
| Upper balcony couple | 374, 619, 855 | 715 | 3 | 713 | 35.99 | 19.45 | 362 | 296 | 55 |
| Cashier at till | 378, 623, 859 | 807 | 4 | 420 | 35.36 | 13.98 | 237 | 172 | 11 |
| Figure under shop arch | 395, 640, 876 | 914 | 2 | 775 | 27.58 | 16.03 | 309 | 450 | 16 |
| Rock ledge beyond right pylon | 383, 628, 864 | 1007 | 3 | 600 | 33.44 | 25.68 | 174 | 423 | 3 |
| Visitor on western pier | 405, 650, 886 | 1107 | 2 | 510 | 52.35 | 22.81 | 327 | 183 | 0 |
| Left diner coat | 389, 634, 870 | 1207 | 2 | 992 | 23.69 | 13.99 | 353 | 604 | 35 |
| Guest beside furnace | 398, 643, 879 | 1307 | 2 | 660 | 27.05 | 17.40 | 327 | 300 | 33 |
| Carved stone below glowing skull | 372, 617, 853 | 1399 | 2 | 1728 | 30.28 | 17.95 | 806 | 750 | 172 |
| Portrait face and dress | 389, 634, 870 | 1490 | 3 | 609 | 32.43 | 14.86 | 329 | 270 | 10 |
| Total | | | | 8635 | 34.10 | 17.38 | 4359 | 3841 | 435 |

Start the visual check with the carved stone and both balconies. For the ski ledge distinguish evergreen pixels protected by the stage mask from the exposed rock. Do not infer a character outline or a material from colour error alone.

For the final strict fit, shared patterns can use a different bank per map entry with unchanged tile bytes. The fitter rejects any change outside the mask or without a per-pixel reduction in error. It assigns spare slots by additional improvement beyond that bank choice. Existing upload limits and palette tables stay fixed. Colab sorts the 45 crops by worsening pixel count, then mean error change. The CSV reports improved and worse pixels separately. Unequal RGB values with equal error count only as a change.

### Final margin fitting

The final RGB pass covers all 45 registrations. It fits the 27 original details first and the 17 margins plus corrected paving second. In generated images the second pass improved 1,351 pixels across 15 of 18 crops relative to the intermediate T87 rendering. No pixel worsened during that pass. The full T86-to-T87 comparison is separate.

Replacing the native-variant seed with a strict fit increased the generated bar ceiling MAE from 53.30 to 57.91. Keep the native-variant and relief steps, then fit the remaining RGB errors using the same protected masks. The generated bar ceiling, lower boardwalk planks and wall above the portrait remained unchanged in this last step. The sum of absolute RGB errors for the 17 generated margins fell from 3,151,753 in run 50697836147 to 3,067,390 in [the updated run](https://github.com/dawnbreath/ws-pocketfighter-kr/actions/runs/50740931209). The corrected paving accounts for another 14,066 units of improvement. These measurements use generated images only.

### T87 actor review candidate

The [actor review notebook](https://colab.research.google.com/github/dawnbreath/ws-pocketfighter-kr/blob/2cf6fa08395acf36d6b14b15df71c132a6387833/tools/T87.ipynb) extends #109 from 45 to 57 crops on a separate branch. It uses the existing Saturn frames for the two parkas, two elephant components, two carriage wheels, three marching children, two skeletons and the skeletal horse. The final pass uses opaque sprite pixels after the existing scenery fit. Only named backdrops may yield to these pixels. The seated swimmer and hanging guest remain protected. No code runs during play.

The historical T85 sheet shows the following mean absolute errors per RGB channel relative to its Saturn sprites. These values use the foreground visible on the sheet, excluding the flat (25, 32, 41) matte. All zoom blocks were uniform. Each WS column starts 336 pixels after the preceding column.

| Group | Saturn origin | Native crop | Zoom | Foreground | T84 | T85 |
|---|---|---|---|---:|---:|---:|
| Parkas | 119,194 | 37 × 30 | 3 | 345 | 74.36 | 25.74 |
| Wheels | 114,354 | 60 × 42 | 2 | 1272 | 26.74 | 15.02 |
| Procession | 62,516 | 112 × 37 | 2 | 977 | 48.24 | 21.52 |
| Skeletal horse | 134,671 | 40 × 39 | 2 | 226 | 32.69 | 17.05 |

Splitting the parka row at native column 18 gives T85 errors of 24.24 for the red coat figure (197 pixels) and 27.74 for the yellow one (148 pixels). These are historical observations only. The actor review uses the original frame alpha and protected rectangles.

[Generated-input CI](https://github.com/dawnbreath/ws-pocketfighter-kr/actions/runs/50756886216) measured 1,913 strict improvements in the actor pass across all twelve registrations, including 57 red and 99 yellow parka fixture pixels. Opaque generated frames yield 8,693 eligible pixels before the test with a transparent sprite. Actual masks and improvements depend on the private track. The original T87 and actor review archives have different names. Keep their extracted files in separate directories because the internal patch paths are shared.

### T87 backdrop review candidate

The [backdrop candidate](https://colab.research.google.com/github/dawnbreath/ws-pocketfighter-kr/blob/598e2c9f3aeca4afea1585f9fa8fc343293331c3/tools/T87.ipynb) extends #110 from 57 to 157 registered crops. The last pass fits 100 exposed background areas across all eight stages. Any overlap with another registered rectangle locks that pixel, even where the original seed layer allowed an override. The old elephant neck and foreleg rectangle has no exposed area outside the two elephant sprites and stays in the seed only.

The 100 new masks contain 203,639 eligible positions before source transparency. A separate coverage-count test compares the intermediate and final maps and requires every pixel outside those masks to match exactly. The rebuild checks that all comparison masks are disjoint. Generated-input CI measured 45,801 improvements across those 100 areas. The palette tables and upload lengths were unchanged. These counts apply only to the generated fixture.

The historical T83 comparison sheet shows the following mean absolute RGB channel differences from the corresponding Saturn image. The values are weighted by displayed pixels after scaling, not by native pixels. The T82 and T83 strips begin 233 and 462 pixels to the right of the Saturn strip. No artwork is stored here.

| Stage | Saturn x,y | Display size | T82 | T83 |
|---|---|---|---:|---:|
| Bar entrance | 290,129 | 97 × 110 | 42.86 | 35.88 |
| Shop arch | 285,253 | 106 × 110 | 34.66 | 32.94 |
| Ski ridge | 267,377 | 142 × 110 | 45.01 | 21.77 |
| Beach deck | 232,546 | 212 × 20 | 36.17 | 32.67 |
| Chinatown clouds | 295,625 | 87 × 110 | 17.73 | 14.66 |
| Hall ceiling | 232,788 | 212 × 32 | 24.99 | 16.95 |
| Cave ceiling | 232,897 | 212 × 61 | 37.56 | 18.85 |
| Mansion sky | 239,997 | 199 × 110 | 22.49 | 19.69 |

Inspect the entrance, arch and deck first on the real candidate. Keep the backdrops ZIP separate from the actor ZIP because their internal patch paths are shared.

### T87 paired backdrop tiles

After the backdrop pass in #111, a pattern can still serve two map cells.
A different index may need **both** cells to change banks at once. The
[paired tile notebook](https://colab.research.google.com/github/dawnbreath/ws-pocketfighter-kr/blob/47a56b177f86481907809b621e7d0c9394c7b3f1/tools/T87.ipynb)
uses the same 157 registrations. For each remaining pair that intersects
an exposed backdrop, the compiler checks all 16 bank combinations in tile
coordinates. It keeps the old colours outside the mask and requires every
changed pixel to reduce absolute RGB error against its own sample. It keeps
the existing pattern number, flip bits, palette contents and upload size.

On the generated fixture the last pass improved 947 pixels across six stages.
The total absolute RGB error fell by 44,959 relative to e8ffbf3. Of those
947 pixels, 545 had already improved once. This brings the distinct backdrop
count from 45,801 to 46,203. ST01 and ST05 stayed unchanged. These numbers
do not predict the improvement on the private Saturn track.

Keep the paired-backdrops ZIP in a separate directory from the #111 ZIP.
The filenames inside the archives are shared.

### T87 cartridge verification at 7b449a2

Using the Japanese WS dump, T79 review ZIP and Saturn Track 01, the rebuild
reproduced T86 SHA-256 `51caa8e10776ba862c9c19e90bcef3d1ac60d9666515f746830d7d466a397164`.
The paired candidate is `c977ca111a4cee047ff99a97d2a4a009fa3b0945cc292ba158177def33a35687`.
Both formats in the review ZIP decoded to that hash from each of the
original, T79 and T86. The private ZIP SHA-256 is
`2196c07fbc51af01cf68242909a1b6dc4bb93137b7f24dd715bbedf30cdd95c0`.

Across 250,378 eligible positions in 157 registrations, mean absolute RGB
error per channel fell from 18.0614 to 15.5557. Of 36,707 changed pixels,
35,254 improved, 1,403 worsened and 50 kept equal error. Review the sky
east of the lift canopy and the aurora above its cables first (164 and 159
worse pixels). Rebuilding e8ffbf3 with those same inputs isolated the effect
of the joint bank search to six improved ST02 pixels, reducing summed
absolute error by 72. All seven other maps matched #111 exactly.

The Beetle probe verified 64 isolated views and restores, 180 cold frames
and 60 transferred frames. In emucap 1.0.0 Mednafen, the five pre-fight
captures from tools/regress.py matched T86. The fight was Ryu vs Ibuki
on ST07. At fight offsets 0, 20, 80 and 200, tools/check_stage_frame.py
verified the background against each cartridge. Fighter tile data and
sprite palettes matched across builds. All four fresh T87 snapshots restored
pixel-identical LCDs. T79 loaded its ten historical states. Its ST00 state
was rejected on T86 and T87 with an invalid snapshot history record.
Keep states with the exact ROM used to capture them. T86's 20 snapshots,
the other seven live battles and hardware remain untested.

### T88 margin colours

Run the following on the T87 paired cartridge and the same Saturn data track.
The destination directory must be new.

```sh
bash tools/build_lcd_probe.sh work/lcd
PYTHONPATH=tools:tools/mock python tools/rebuild_t88.py T87.ws track.bin work/T88 --lcd-probe work/lcd/lcd-probe
```

The builder enumerates the existing opaque patterns with four flips and
four palette banks each. Two entries that render the same colours can
use the same pattern. Freed slots go to the largest strict improvements
inside the 18 T87 margin samples. Every changed RGB value must reduce
absolute error against the corresponding Saturn pixel. The final check
decodes all 36 × 26 cells from each cartridge block. No palette, upload
length, game code or Korean text changes are needed.

Two builds produced SHA-256 `9d2b6affa824c8c52d4e85c31e4509a401d346475eb9c77817b58604a9ead15a`.
IPS and xdelta from the original, T79, T86 and T87 all reproduced it.
The private ZIP SHA-256 is `cb98b90125f3ab2ebdbf45830586368b01d958603e5df2daf14524b5a8795d80`.

| Stage | Improved over T87 | Worse than T86 before | Worse than T86 after |
|---|---:|---:|---:|
| Bar | 0 | 86 | 86 |
| Toy shop | 52 | 106 | 98 |
| Ski slopes | 235 | 323 | 252 |
| Beach | 510 | 186 | 150 |
| Chinatown | 307 | 218 | 156 |
| Furnace | 0 | 90 | 90 |
| Cavern | 0 | 220 | 220 |
| Mansion | 7 | 174 | 174 |

The sum of absolute RGB errors fell by 180,098 across 1,111 pixels.
The isolated probe passed 64 views and restores, 180 boot frames and
60 transferred frames. In emucap 1.0.0 Mednafen, the ordinary T07 route
matched five pre-fight LCDs and four mansion captures at battle offsets
0, 20, 80 and 200. The seven edited mansion pixels were outside these views.

For controlled coverage, follow tools/regress.py SEQ through story3.
Break at IP 0x8760 in the stage loader and continue the A taps until it
stops. Save the loader state separately for each ROM. After each reload,
write the little-endian stage number to physical 0x13000 before stepping.
For each stage check frames 70, 110, 241, 421 and 510 with check_stage_frame.py.
All 40 pairs passed with identical fighter tile buffers and sprite palettes.
All 664 changed screen positions occurred on changed map pixels. T88
intro and combat snapshots at frames 70 and 510 restored identical LCDs.

An additional frame 120 failed the single-scroll comparison on T87 and
T88. Repeating from frame 119 confirmed a vertical scroll transition from
12 to 14. Using 12 for the first eight scanlines and 14 for the rest
explained the visible background on both versions across all eight stages.
This diagnostic is separate from the 40 passing pairs. Hardware, natural
routes to every stage and in-game saves remain untested.

### T89 additional margin tiles

Use the T86 reference and T88 candidate in that order. NASM assembles
both versions of the stage loader. The extension is disabled by default
to preserve earlier builds. Use a fresh output directory.

```sh
bash tools/build_lcd_probe.sh work/lcd
PYTHONPATH=tools:tools/mock python tools/rebuild_t89.py T86.ws T88.ws track.bin work/T89 --lcd-probe work/lcd/lcd-probe
```

For each cell, keep every RGB value outside the 18 registered margins.
Only consider changed colours that strictly reduce absolute RGB error
against the registered Saturn sample. Rank eligible banks and then cells
by the number of T86 regressions recovered, breaking ties by summed error
reduction. Reuse reflected copies of the same index pattern.

The eight stage records start at ROM offset 0xB0000 with stride 0x800.
Each contains 32 new 4bpp patterns and the first 20 bytes of tile 64.
The optional loader maps bank CB through C2 and transfers 1,044 bytes
to 0x8400–0x8813 via WSC general DMA. It skips those ten original words
in the CPU copy. The cache ends at 0x8385. The entry address, original
palette and tile tables, lighting routine, fighter hooks and Korean text
stay unchanged. The isolated LCD probe checks the data, while the live
Mednafen captures check the actual loader and its tile RAM.

A CPU-only prototype changed the timing of the stage introduction.
A transfer of just the new 1,024 bytes still shifted Ibuki's entrance
at ST02 frame 241. Moving the ten words to DMA and adjusting the loader
phase resolved this discrepancy on emucap 1.0.0 Mednafen. Hardware DMA
timing remains unverified.

| Stage | Improved over T88 | Worse than T86 before | Worse than T86 after |
|---|---:|---:|---:|
| Bar | 643 | 86 | 0 |
| Toy shop | 906 | 98 | 2 |
| Ski slopes | 403 | 252 | 42 |
| Beach | 1,302 | 150 | 16 |
| Chinatown | 1,108 | 156 | 55 |
| Furnace | 542 | 90 | 23 |
| Cavern | 1,153 | 220 | 38 |
| Mansion | 976 | 174 | 73 |

Across all eight decoded maps, 7,033 pixels improved and none worsened
against T88. Summed absolute RGB error fell by 533,040. T86 still has
lower error at 249 positions, including 73 above the mansion portrait.
Two builds and ten IPS/xdelta paths from the original, T79, T86, T87
and T88 produced SHA-256
`81a911ba352745f415b3dcecbe5bf1eeed1f48ac5ee18011d838ef763f2c205f`.
Private review archive SHA-256
`a4929aaf3c892db2f868f624b250d00ef9bbb6a55e246f52a28811a6ab5a7991`.

The T88 verification route passed 64 isolated views and restores, 180
boot frames and 60 transferred frames. Five ordinary pre-fight LCDs and
four mansion frames matched T88. The controlled stage selector gave 40
paired frames at offsets 70, 110, 241, 421 and 510. All 6,973 changed
positions mapped to edited background pixels. Fighter tile buffers and
sprite palettes matched. Frame 120 again failed the single-scroll test.
The T88 split-scroll diagnostic (first eight scanlines at 12, remainder
at 14) accounted for all 790 differences on those eight additional pairs.
The 16 T89 intro and fight snapshots restored identical LCDs. Prior
snapshot compatibility, cartridge saves and hardware remain untested.

## T90 margin palettes

Build a963422 extends T89 (PR #114). Use a new output directory and the same
private Saturn data track as T89.

```sh
PYTHONPATH=tools:tools/mock python tools/rebuild_t90.py T86.ws T89.ws track.bin out90 --lcd-probe "$WS_LCD_PROBE"
```

Expected T90 SHA-256 is `b21d3b9cf826dea1247459cc1d586deb5653f9be6dad544bfae7fed665697d93`.
Two independent builds matched. The solver groups 32 affected cells into
four sets per stage at most. Each set has up to eleven colours. Bank CA
holds 16 brightness tables per stage at stage × 4096 + level × 256.
Stage entry and lighting use the same far routine at 7000:FFC3. After the
128-byte palette DMA, it copies slots 5–15 of rows 4–7, preserving slots
0–4 and the sprite rows. The bank CB pattern transfer now starts at
VRAM 83A0 and writes 1,140 bytes through 8813, making bank-1 tiles
29–31 available for private copies of shared patterns.

ST00 through ST07 recovered 0, 2, 42, 16, 55, 23, 38 and 73 pixels.
Decoding each map at each of 16 brightness offsets reproduced T86 at
these positions and T89 everywhere else. Across the 157 registered
Saturn comparison regions, 40,462 of 250,378 eligible pixels improved
from T86 and none worsened. Mean absolute channel error fell from
18.0614 to 14.5976. This covers the sampled background regions only.

Mednafen 1.0.0 matched T89 on five pre-fight screens, four mansion
fight frames and the pause and resume captures. With the stage selected
at load time, 40 pairs at frames 70, 110, 241, 421 and 510 showed 168
changed screen pixels, all inside the predicted positions. At frame
120 the top eight lines still used scroll 12 and the rest used 14.
That split accounted for all 52 differences in the eight additional
pairs. All 16 supplied T90 states restored. Hardware timing, cartridge
saves, older snapshots and natural progression through every stage
remain untested.

## T91 review state compatibility

Use the original T88, T89 and T90 review ZIPs in one directory. The
commands require fresh output paths and the T90 ROM from PR #115.

```sh
export PYTHONPATH=tools:tools/mock
python tools/audit_stage_states.py T90.ws reviews audit emucap-mcp mednafen
python tools/stage_state_guide.py reviews audit/audit.csv T91-states.zip
```

In emucap 1.0.0 Mednafen, loading all 32 earlier snapshots on T90
returned "invalid snapshot history record". The 16 native snapshots
restored twice each, matched the archived LCD on load and passed the
background checker on load and 40 frames later. Replays produced the same
RGB hashes. Both checkpoints avoid applying a single scroll offset to
split-scroll frames. For example, 60 frames after ST00 intro the top
eight lines match vertical offset 22 and the remaining lines match 24.

Keep both output paths private. Extract the guide and open index.html.
It identifies published snapshots locally by SHA-256 and links to the
corresponding native T90 scene. It never rewrites a snapshot. Personal
progress, T87 and earlier snapshots and cartridge saves were not tested.

## T92 single-use scenery patterns

Build 33bb1c1 takes the T90 ROM. T91 added review tools only.

```sh
PYTHONPATH=tools:tools/mock python tools/rebuild_t92.py T90.ws track.bin out92 --lcd-probe "$WS_LCD_PROBE"
```

Three builds produced SHA-256
`22e188c540821caf6a5f9f92ce5790e832708bd6aad28fae9c256ff7245b3f70`.
The builder keeps T90's sorted RGB444 entries pinned in rows 4–7 and
fills unused slots from the stage's existing brightness ramps. It ranks
candidate rows by aggregate error reduction on single-use cells. A cell
can switch rows only if every changed pixel lies in an eligible sample
and strictly reduces the sum of absolute RGB differences. The final
decoder checks that all other pixels remain unchanged at all 16 light
levels. No changes to loader code, transfer sizes or Korean assets.

Across 157 regions, 6,420 of 250,378 pixels improved and none worsened.
Mean absolute channel error fell from 14.5976 to 14.2761 at default
brightness. ST00 through ST07 contributed 527, 1,598, 1,256, 826, 591,
652, 363 and 607 improved pixels in 259 cells overall.

In emucap 1.0.0 Mednafen the five pre-fight screens, four ST07 battle
captures and pause/resume matched T90. Selecting each stage before the
loader yielded 10,724 changed LCD pixels across 40 pairs at frames 70,
110, 241, 421 and 510. At frame 120 the T90 split-scroll check accounted
for 1,511 additional pixels across eight pairs. No differences outside
predicted locations. Fighter pattern memory, sprite palettes and reserved
HUD slots matched. The 16 included snapshots belong to T92. The local
picker maps earlier review files to equivalent scenes without importing
their state. Hardware and natural progression through all stages remain
untested.

## T93 shared scenery patterns

Build 75ea7e3 takes the T92 ROM and the same private Saturn track.

```sh
PYTHONPATH=tools:tools/mock python tools/rebuild_t93.py T92.ws track.bin out93 --lcd-probe "$WS_LCD_PROBE"
```

Three builds produced SHA-256
`9685cca33371976a1041273273fe11debc4165b86027b103af0b71438575e8d9`.
The T92 command still reproduces its input to this step byte for byte.

The fitter reverses map flips before combining costs for every user of
a pattern. For two or three users it tries all palette combinations.
Larger groups try switching one row at a time. Any changed pixel must
strictly reduce absolute RGB error inside a registered sample. Individual
copies are ranked by additional gain and assigned only to unreferenced
slots inside the existing upload. This used 57 free slots across seven
stages. The mansion improved using shared patterns alone. Palette data,
transfer sizes, runtime code and Korean text are unchanged.

Across 157 regions, 3,694 of 250,378 pixels improved over T92 and none
worsened. Mean absolute channel error fell from 14.2761 to 13.7607.
ST00 through ST07 contributed 986, 375, 863, 190, 136, 826, 256 and 62
improved pixels in 128 map cells. All 16 light levels on all eight maps
preserved every position outside the default brightness change mask.

Mednafen 1.0.0 matched the five pre-fight screens exactly. Four ordinary
ST07 fight captures differed by 30 background pixels each. Pause and
resume differed by 29 and 30 pixels with identical foreground maps.
Across eight stages selected at load time, 48 pairs at frames 70, 110,
120, 241, 421 and 510 showed 8,497 changed pixels, all within predicted
locations. Frame 120 used the T90 split-scroll check. Fighter patterns,
sprite palettes and reserved HUD entries matched. The review ZIP includes
16 native T93 snapshots. Old snapshots, cartridge saves, hardware timing
and a natural run through all stages remain unverified.

## T94 background colour ramps

Build 18e4943 takes T93 and the same private Saturn data track.

```sh
PYTHONPATH=tools:tools/mock python tools/rebuild_t94.py T93.ws track.bin out94 --lcd-probe "$WS_LCD_PROBE"
```

Expected SHA-256 is
`61361f4a220204ada02c828806c61a4cf46a56ea1dbc13ce92103e5763790b82`.
The builder pins colours used by shared tiles. For each extended row it
tries RGB444 samples rounded from eligible Saturn pixels and accepts
substitutions only when every affected pixel can stay identical or
strictly improve inside its registered region. It derives all 16 levels
of each replacement from the stage's normal brightness. The second pass
offers these rows to other single-use patterns with the first pass as
its baseline. The loader, Korean text and fonts are unchanged.

Across 157 registrations, 2,726 of 250,378 eligible pixels improved from
T93 and none worsened. Mean absolute channel error fell from 13.7607 to
13.6919. ST00 through ST07 contributed 417, 428, 173, 362, 368, 438, 204
and 336 improved pixels. The change covers 143 cells, including 17 map
entry changes. All 83 changed palette entries matched the expected
ramps. Levels 0 and 15 matched T93 everywhere. All intermediate levels
matched outside the default brightness change mask.

Mednafen 1.0.0 matched five pre-fight screens, four ordinary mansion
battle captures and pause/resume exactly. Loading each stage under
controlled conditions gave 3,695 differing screen pixels in 48 pairs
at frames 70, 110, 120, 241, 421 and 510. Every difference was inside
the predicted mask. Frame 120 used the T90 split-scroll check. Fighter
patterns, HUD slots and sprite palettes matched T93. All 16 supplied
T94 snapshots restored. Historical states, cartridge saves, hardware
timing and natural progression through every stage remain unverified.
