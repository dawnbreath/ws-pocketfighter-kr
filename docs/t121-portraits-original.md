# T121 The other nine portraits next to the original select screen

Input: T117 (`tools/rebuild_t119.py` builds T121 now). Output SHA-256: `8f6363e269ae7b06080d187c645c49a117ef9adc704d4dce1afbe5f7ea5b9d91`.

Reference: public videos and screenshots of the original game's select and versus screens (arcade version, which has the same drawings), viewed by eye. No Saturn capture of those screens was at hand. The pictures are not in the repository.

- Ryu, Ken: brown hair, bare fingertips and red glove for Ryu; grey-purple belt for Ken; white in the eyes and teeth.
- Chun-Li: dark green bracelet with metal band and spikes, brown tights apart from the blue skirt, brown hair at the sides.
- Sakura: yellow scarf, bare belly, red under the shirt, brown eyes.
- Lei-Lei: yellow hat band and talisman, red collar with a yellow gem, red top with a yellow hem, purple-grey trousers and sleeves.
- Felicia: green eyes, red claws, light blue strands, bare neck.
- Tabasa: red hair where it was black, white coat apart from the skin, brown belt and strap under the buckle, orange gem, violet eyes.
- Dan: grey collar, brown hair and brows, white eyes and teeth, red tongue.
- Gouki: brown beads, blue-grey gi, white hair tie and teeth, red eyes, red flames.
- Morrigan: skin below the chin down to the neckline, on the user's request. The original has the suit there.

Versus screen: Gouki's shared solid tile took the hair colour on his gi, as the screen cuts the hair cell off. `crop_second` in `tools/portrait_colours.py` leaves the second palette row out then.

Viewed in the game: select screen and versus screen for all twelve. Torn frames: 0 on routes 0 and 5. Not run: emucap harness, Mednafen standalone, real hardware.
