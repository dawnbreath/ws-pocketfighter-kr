; T113: the fighter of the best player on the ranking screen.
; It has the tiles of the player select, 131 slots lower. portraits.asm takes
; the places of its four groups from RAM now, and blank_screen.asm moves the last
; one while the backdrop of the title is shown.
; Bank 09, near-called instead of the choice of the small fighter in
; portraits.asm: SI = group, AL = fighter+1. Returns AL.
bits 16
cpu 186
%include "stage_layout.inc"
org AT
jmp short choice
; Instead of the first call of shown in portraits.asm (ZF set: on the map). The
; portrait scrolls in, and its first lines come before the cell that shown knows.
cmp word [BASES+6],RANKING
jne .shown
cmp byte [PORTRAIT_OWN+3],0
je .shown
cmp ax,ax
ret
.shown:
jmp near SHOWN

; Instead of find_tile for a tile of the resync: DX = its hash, 0 = empty. An
; empty tile can be one colour of a portrait, but only while that is shown; the
; owner of the group stays known on the next screens. ZF clear: no such tile.
find:
or dx,dx
jnz .find
cmp byte [PORTRAIT_USED],0
jne .find
or sp,sp
ret
.find:
jmp near FIND_TILE

choice:
or si,si
jnz .group
mov al,[0x8215]                 ; LOSER
ret
.group:
cmp si,3
jne .end
cmp word [BASES+6],RANKING
jne .end
xor al,al                       ; its palette has the score there
.end:
ret
