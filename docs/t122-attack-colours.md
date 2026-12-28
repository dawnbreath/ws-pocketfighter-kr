# T122 Colours for every captured attack, corrected portraits

Input: T117 → `tools/rebuild_t119.py` (portraits) → `tools/rebuild_t122.py`. Output SHA-256: `a18354877e46f687abb7cb3bf733c6e15083c676674538875bed8367ef10774c`, **8 MiB**.

## Why attacks had no colours

Both colour tables were full. Of 52,752 captured pairs of tile and fighter, 22,261 had no row, so those tiles showed the skin ramp only. The colours of most of them had been made for T109 and T110 already.

## Change

- The ROM grows from 4 to 8 MiB (header size byte 6 → 8). The new half stands below the old one, so all old bank numbers stay.
- The second colour table moves from banks 05–08 to the 64 new banks (80–BF): bank = hash bits 15–10, group = hash bits 5–0. The row format stays. Banks 05–08 are free.
- Two patches of equal length in the search of the 17 hook banks and bank 09. No other code changes.
- Wrong automatic colours corrected by hand in `data/palettes/t122.json`: Zangief (trunks, beard, wristbands, bear costume), Gouki (hair), Chun-Li (hair in the spinning kick), Ryu, Sakura, Morrigan. `tools/repaint_colours.py --edits` copies them to poses with the same tiles.
- Portraits, on the user's list (`data/palettes/t119.json`): Gouki's teeth, Morrigan's skin above the suit only, Ryu's fingers, Ken back to T120, Chun-Li's strap and studs, Tabasa's white top, gem and buckle.

## Checks

- Fights not used for the colours (T121 → T122, before their own tiles were added): attack poses with a third or more of the tiles plain 7.1 % → 0.04 %, plain tiles in attacks 8.1 % → 4.4 %. Zangief is left out of this count, as his skin fills most tiles.
- The same ROM code in 4 and 8 MiB gives identical RAM and frames over 2,000 frames on four routes.
- Torn frames: 0 in 900 frames on each of routes 0, 2, 4, 5, 7, 9 and 11.
- Viewed: attack atlas of all twelve, fights of eleven routes, select screen of all twelve, versus and winner screens.
- 16 rows are left out for equal keys or a row for all fighters; 13 of them are tiles painted by hand.
- pytest: 271 pass, 3 fail only because Galmuri11.ttf is not in this container.

Reference for the colours: public screenshots of the Saturn and arcade versions, viewed by eye. No reference picture, capture or ROM is in the repository.

## Limits

- Winner screen: the small loser is still in the skin ramp only, as in T121. Its tiles have no rows yet.
- The ROM needs an emulator or a flash cart that takes 64 Mbit. Not run on real hardware, in the Mednafen standalone or with the emucap harness.
- Poses that no capture has reached can still have plain tiles.
- Hand edits cover the poses that were seen to be wrong. Single tiles of rare costumes can still have a neighbour's colour.
