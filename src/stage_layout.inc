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
