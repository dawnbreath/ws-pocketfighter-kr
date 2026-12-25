%define STAGE_ROM_BANK 0xCE
%define STAGE_LUT_BYTES 0x800
%define STAGE_TILE_RAM 0x8800
; Immediately above the existing per-fighter context map (8300..837F).
%define STAGE_BANK_CACHE 0x8380
%define STAGE_BLOCK_CACHE 0x8382
%define STAGE_MAGIC_CACHE 0x8384
%define STAGE_MAGIC 0xB677
; T90: stage index times 4096 in bank CA. Ends before tile 29 at 83A0.
%define STAGE_EXTRA_LUT 0x8386
%define STAGE_PALETTE_COPY 0xFFC3
; T106 revision 5 (stage_tiles.asm): tiles below LIMIT in bank 0.
%define STAGE_LOW_BANK 0xC3
%define STAGE_LOW_OWNER 0x8388
%define STAGE_LOW_LIMIT 0x838A
; T107 (round_end.asm): palette rows of both fighters until the battle map leaves.
%define KEEP_P1 0x838C
%define KEEP_P2 0x838E
; T108 (portraits.asm): portrait in each of four slot groups, fighter+1 or 0.
%define PORTRAIT_OWN 0x8210
; Not 0 while a portrait is on screen, and the colour rows of the small fighters.
%define PORTRAIT_USED 0x8216
%define PORTRAIT_ROWS 0x821C
