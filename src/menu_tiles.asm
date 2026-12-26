; T111: text tiles outside battles.
; The game writes these tiles straight to the 2bpp area. The rolling resync in
; col.asm copies them to the 4bpp tiles that are shown, 32 tiles per VBlank, but
; it stopped 255 frames after a change of scene. Letters that came later showed
; pieces of older tiles. It now goes on for as long as no battle runs.
; Near-called from the VBlank colour hook, DS=0.
bits 16
cpu 186
%include "colour_layout.inc"
%ifdef MAP_FLAG                 ; T112
%include "stage_layout.inc"
%define BATTLE BATTLE_MAP
%else
%define BATTLE 0x1011           ; bit 5
%endif
org 0x17A0                      ; from 0327: ZF set = no resync in this VBlank
%ifdef MAP_FLAG
    call near 0x04E6             ; battle_map.asm
    call near 0x0FEC             ; ready_tiles.asm: a pose of the talk
%endif
%ifdef QUIET                     ; T113: opening.asm has converted all
    cmp byte [QUIET],0
    jne .none
%endif
    cmp byte [RESYNC_LEFT],0
    jne .count
    cmp byte [FIGHT_ACTIVITY],0
    jne .none
    test byte [BATTLE],0x20
    jnz .none
    or al,1
    ret
.count:
    dec byte [RESYNC_LEFT]
    or al,1
    ret
.none:
    xor ax,ax
    ret
%if ($-$$)>0x30
%error no room
%endif
