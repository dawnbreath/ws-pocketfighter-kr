; T113: more tiles while the screen has one colour.
; menu_tiles.asm converts 32 tiles per VBlank, so a new screen faded in with
; pieces of the last one. While all shades are equal nothing can be seen, and
; four batches run in one VBlank.
; In the colour hook, from 038E and 039A at the end of a batch. DS=0, BX = next tile.
bits 16
cpu 186
%include "colour_layout.inc"
%define NEXT 0x0332             ; the next batch
org AT
    mov [RESYNC_CURSOR],bx
    test [BATCHES],bx           ; from opening.asm: 0 or 0x60
    jz .end
    jmp near NEXT
.end:
    ret
%if ($-$$)>14
%error no room
%endif
