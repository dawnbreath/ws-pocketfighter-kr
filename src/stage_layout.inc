%define STAGE_ROM_BANK 0xCE
%define STAGE_LUT_BYTES 0x800
%define STAGE_TILE_RAM 0x8800
; Immediately above the existing per-fighter context map (8300..837F).
%define STAGE_BANK_CACHE 0x8380
%define STAGE_BLOCK_CACHE 0x8382
%define STAGE_MAGIC_CACHE 0x8384
%define STAGE_MAGIC 0xB677
; T112 (battle_map.asm): bit 5 set while a stage is on the background map.
%define BATTLE_MAP 0xD086
; High byte of a front map cell; palette 8 there means the frame of a text box.
%define TEXT_FRAME 0x1800+(12*32+8)*2+1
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
; T112 (talk.asm): the talk after the last fight.
%define TALK 0xD088             ; 1 while its stage and text frame are shown
%define STEP 0xD089             ; 0 none, 1 a pose is prepared, 3 ready, 2 shown
%define OLD_COUNT 0xD08A        ; sprites on screen until the pose is ready
%define SOURCE2 0xD08C          ; 2bpp and 4bpp tiles that portraits.asm works on
%define TARGET4 0xD08E
